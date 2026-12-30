"""Treina um modelo YOLO com as suas imagens e exporta para o NEXUS R6.

1. pip install -r requirements-train.txt
2. Rotule as imagens (ex.: Label Studio ou CVAT) e exporte no formato YOLO.
   Use como nome de cada classe o nome da arma na biblioteca, como "R4-C".
3. python tools/treinar_yolo.py caminho/do/data.yaml
4. No aplicativo: Settings, Instalar modelo, e escolha o .onnx indicado no fim.
"""

import argparse
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Treino do detector de armas")
    parser.add_argument("data", type=Path, help="arquivo data.yaml do conjunto de imagens")
    parser.add_argument("--base", default="yolo11n.pt", help="modelo inicial (n = mais leve)")
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=8, help="reduza se faltar memória de vídeo")
    parser.add_argument("--device", default=None, help='"0" para a GPU, "cpu" para o processador')
    args = parser.parse_args()
    if not args.data.is_file():
        parser.error(f"Arquivo não encontrado: {args.data}")

    from ultralytics import YOLO

    model = YOLO(args.base)
    model.train(data=str(args.data.resolve()), epochs=args.epochs, imgsz=args.imgsz,
                batch=args.batch, device=args.device)
    best = YOLO(model.trainer.best)
    # Confere em imagens que não entraram no treino (a divisão "val").
    metrics = best.val(data=str(args.data.resolve()), imgsz=args.imgsz, device=args.device)
    path = best.export(format="onnx", imgsz=args.imgsz)
    print(f"\nPrecisão média na validação (mAP50): {metrics.box.map50:.1%}")
    print(f"Modelo pronto: {Path(path).resolve()}")


if __name__ == "__main__":
    main()
