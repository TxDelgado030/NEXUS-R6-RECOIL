"""Detector YOLO, executado a partir de um arquivo ONNX.

O modelo é treinado com o Ultralytics (tools/treinar_yolo.py) e exportado
para ONNX. Assim o aplicativo não precisa do PyTorch, que sozinho somaria
gigabytes ao executável. Sem modelo, o estado é "pending" e nada é inventado.
"""

from __future__ import annotations

import ast
import os
from pathlib import Path
from threading import RLock

from .. import config  # noqa: F401
import cv2
import numpy as np

from ..errors import InvalidModel

IOU_THRESHOLD = 0.5


class YoloModel:
    def __init__(self, path: Path) -> None:
        try:
            import onnxruntime as ort
        except ImportError as exc:
            raise InvalidModel(
                "O pacote onnxruntime não está instalado. Rode: pip install onnxruntime"
            ) from exc
        try:
            # Lê os bytes para não deixar o arquivo travado no Windows.
            self.session = ort.InferenceSession(
                path.read_bytes(), providers=["CPUExecutionProvider"]
            )
        except Exception as exc:  # o onnxruntime lança tipos próprios variados
            raise InvalidModel("O arquivo não é um modelo ONNX válido.") from exc
        self.names, self.task = self._metadata()
        self.input = self.session.get_inputs()[0]
        self.size = self._input_size()
        self._check()

    def _metadata(self) -> tuple[dict[int, str], str]:
        meta = self.session.get_modelmeta().custom_metadata_map
        try:
            names = ast.literal_eval(meta["names"])
            if isinstance(names, (list, tuple)):
                names = dict(enumerate(names))
            names = {int(k): str(v) for k, v in names.items()}
        except (KeyError, ValueError, SyntaxError, AttributeError, TypeError) as exc:
            raise InvalidModel(
                "O modelo não traz os nomes das classes. Exporte com o Ultralytics: "
                "model.export(format='onnx')."
            ) from exc
        task = meta.get("task", "detect")
        if not names or task not in ("detect", "classify"):
            raise InvalidModel("Só são aceitos modelos YOLO de detecção ou de classificação.")
        return names, task

    def _input_size(self) -> tuple[int, int]:
        shape = self.input.shape
        if len(shape) != 4 or shape[1] != 3:
            raise InvalidModel("A entrada do modelo não é uma imagem RGB.")
        # Dimensões dinâmicas chegam como texto; usa o padrão da tarefa.
        default = 224 if self.task == "classify" else 640
        height, width = (d if isinstance(d, int) else default for d in shape[2:])
        return height, width

    def _check(self) -> None:
        """Roda uma imagem vazia: um modelo incompatível falha já na importação."""
        try:
            self.predict(np.zeros((64, 64, 3), np.uint8), 0.5)
        except InvalidModel:
            raise
        except Exception as exc:
            raise InvalidModel("O modelo não tem o formato de saída esperado do YOLO.") from exc

    def _run(self, tensor: np.ndarray) -> np.ndarray:
        dtype = np.float16 if "float16" in self.input.type else np.float32
        blob = tensor.transpose(2, 0, 1)[None].astype(dtype) / 255
        return self.session.run(None, {self.input.name: blob.astype(dtype)})[0].astype(np.float32)

    def predict(self, image: np.ndarray, confidence: float) -> list[dict]:
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        if self.task == "classify":
            return self._classify(rgb, confidence)
        return self._detect(rgb, confidence)

    def _classify(self, rgb: np.ndarray, confidence: float) -> list[dict]:
        height, width = self.size
        source_h, source_w = rgb.shape[:2]
        # Mesmo preparo do Ultralytics: menor lado no tamanho certo, corte central.
        scale = max(height / source_h, width / source_w)
        resized = cv2.resize(
            rgb,
            (max(width, round(source_w * scale)), max(height, round(source_h * scale))),
            interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR,
        )
        top, left = (resized.shape[0] - height) // 2, (resized.shape[1] - width) // 2
        scores = self._run(resized[top : top + height, left : left + width]).ravel()
        if len(scores) != len(self.names):
            raise InvalidModel("A saída do modelo não corresponde às classes dele.")
        best = int(scores.argmax())
        if scores[best] < confidence:
            return []
        return [{"class_name": self.names[best], "confidence": float(scores[best]), "box": None}]

    def _detect(self, rgb: np.ndarray, confidence: float) -> list[dict]:
        height, width = self.size
        source_h, source_w = rgb.shape[:2]
        # Letterbox: reduz mantendo a proporção e completa com cinza.
        scale = min(height / source_h, width / source_w)
        new_w, new_h = max(1, round(source_w * scale)), max(1, round(source_h * scale))
        left, top = (width - new_w) // 2, (height - new_h) // 2
        canvas = np.full((height, width, 3), 114, np.uint8)
        canvas[top : top + new_h, left : left + new_w] = cv2.resize(rgb, (new_w, new_h))
        output = self._run(canvas)
        if output.ndim != 3 or output.shape[0] != 1:
            raise InvalidModel("O modelo não tem o formato de saída esperado do YOLO.")
        boxes, scores, classes = self._decode(output[0], confidence)
        results = []
        for (x1, y1, x2, y2), score, cls in zip(boxes, scores, classes):
            xs = np.clip((np.array([x1, x2]) - left) / scale, 0, source_w)
            ys = np.clip((np.array([y1, y2]) - top) / scale, 0, source_h)
            results.append(
                {
                    "class_name": self.names[int(cls)],
                    "confidence": float(score),
                    "box": [float(xs[0]), float(ys[0]), float(xs[1]), float(ys[1])],
                }
            )
        return sorted(results, key=lambda r: -r["confidence"])

    def _decode(self, out: np.ndarray, confidence: float):
        count = len(self.names)
        if out.shape[0] == 4 + count:
            # YOLOv8/11: uma coluna por candidato (cx, cy, w, h, nota por classe).
            out = out.T
            classes = out[:, 4:].argmax(axis=1)
            scores = out[np.arange(len(out)), 4 + classes]
            keep = scores >= confidence
            centers, sizes = out[keep, :2], out[keep, 2:4]
            boxes = np.hstack([centers - sizes / 2, centers + sizes / 2])
            scores, classes = scores[keep], classes[keep]
            if not len(boxes):
                return boxes, scores, classes
            # Desloca cada classe para uma região própria: a supressão de
            # caixas repetidas só compara caixas da mesma classe.
            shifted = boxes + (classes * 10_000)[:, None]
            xywh = np.hstack([shifted[:, :2], shifted[:, 2:] - shifted[:, :2]])
            index = cv2.dnn.NMSBoxes(xywh.tolist(), scores.tolist(), confidence, IOU_THRESHOLD)
            index = np.array(index, dtype=int).ravel()
            return boxes[index], scores[index], classes[index]
        if out.shape[1] == 6:
            # Modelos de ponta a ponta: (x1, y1, x2, y2, nota, classe) já filtrados.
            out = out[out[:, 4] >= confidence]
            return out[:, :4], out[:, 4], out[:, 5].astype(int)
        raise InvalidModel("A saída do modelo não corresponde às classes dele.")


class Detector:
    """Mantém o modelo carregado e informa o estado para a interface."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._lock = RLock()
        self._model: YoloModel | None = None
        self._error: str | None = None
        self.reload()

    def reload(self) -> None:
        with self._lock:
            self._model = self._error = None
            if self.path.exists():
                try:
                    self._model = YoloModel(self.path)
                except InvalidModel as exc:
                    self._error = exc.message

    def install(self, candidate: Path) -> None:
        """Só substitui o modelo atual depois que o novo passa na verificação."""
        model = YoloModel(candidate)
        with self._lock:
            os.replace(candidate, self.path)
            self._model, self._error = model, None

    def remove(self) -> None:
        with self._lock:
            self.path.unlink(missing_ok=True)
            self._model = self._error = None

    @property
    def status(self) -> dict:
        with self._lock:
            if self._model:
                return {
                    "state": "ready",
                    "message": f"Modelo carregado com {len(self._model.names)} classe(s).",
                    "task": self._model.task,
                    "classes": list(self._model.names.values()),
                }
            if self._error:
                return {"state": "error", "message": self._error, "task": None, "classes": []}
            return {
                "state": "pending",
                "message": "Nenhum modelo YOLO instalado.",
                "task": None,
                "classes": [],
            }

    def predict(self, image: np.ndarray, confidence: float) -> list[dict]:
        with self._lock:
            model = self._model
        return model.predict(image, confidence) if model else []
