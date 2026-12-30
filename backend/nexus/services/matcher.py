"""Comparação com a biblioteca de referências (OpenCV).

Como funciona:
1. O SIFT acha pontos marcantes nas duas imagens e descreve cada um.
2. Cada ponto da referência procura o mais parecido na imagem analisada. O
   par só vale se for bem melhor que o segundo colocado (teste de Lowe).
3. O RANSAC procura uma transformação (posição, rotação, escala, perspectiva)
   que explique os pares. Os que concordam com ela são os "pontos confirmados".

Coincidências isoladas não concordam entre si, então poucos pontos
confirmados significam "não reconhecido". O método encontra a mesma arte ou
um ângulo muito próximo; não generaliza para outro ângulo da arma em 3D.
Para isso existe o modelo YOLO.
"""

from __future__ import annotations

from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass
from threading import Lock

from .. import config  # noqa: F401  (define o limite de pixels antes do cv2)
import cv2
import numpy as np

MAX_SIDE = 1280
MAX_FEATURES = 2500
LOWE_RATIO = 0.72
OVERLAP = 0.4
AMBIGUOUS_RATIO = 0.75
MIN_COVERAGE = 0.12


@dataclass(frozen=True)
class Features:
    points: np.ndarray  # (N, 2), em pixels da imagem original
    descriptors: np.ndarray | None
    size: tuple[int, int]  # largura, altura


@dataclass(frozen=True)
class Match:
    inliers: int
    reference_points: int
    box: tuple[float, float, float, float] | None  # x1, y1, x2, y2

    @property
    def similarity(self) -> float:
        """Fração dos pontos da referência confirmada na imagem."""
        return self.inliers / self.reference_points if self.reference_points else 0.0


def extract(image: np.ndarray) -> Features:
    height, width = image.shape[:2]
    scale = min(1.0, MAX_SIDE / max(width, height))
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    if scale < 1:
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    keypoints, descriptors = cv2.SIFT_create(nfeatures=MAX_FEATURES).detectAndCompute(gray, None)
    points = np.float32([k.pt for k in keypoints]).reshape(-1, 2) / scale
    return Features(points, descriptors, (width, height))


def compare(query: Features, reference: Features) -> Match:
    total = len(reference.points)
    empty = Match(0, total, None)
    if query.descriptors is None or reference.descriptors is None:
        return empty
    if len(query.points) < 8 or total < 8:
        return empty
    pairs = cv2.BFMatcher(cv2.NORM_L2).knnMatch(reference.descriptors, query.descriptors, k=2)
    good = [p[0] for p in pairs if len(p) == 2 and p[0].distance < LOWE_RATIO * p[1].distance]
    # Vários pontos caindo no mesmo destino inflariam a contagem: fica o melhor.
    best: dict[int, cv2.DMatch] = {}
    for m in good:
        if m.trainIdx not in best or m.distance < best[m.trainIdx].distance:
            best[m.trainIdx] = m
    if len(best) < 8:
        return empty
    source = np.float32([reference.points[m.queryIdx] for m in best.values()])
    target = np.float32([query.points[m.trainIdx] for m in best.values()])
    tolerance = max(3.0, max(query.size) / MAX_SIDE * 4)
    matrix, mask = cv2.findHomography(source, target, cv2.RANSAC, tolerance)
    if matrix is None or not _plausible(matrix, reference.size):
        return empty
    kept = target[mask.ravel() == 1]
    if len(kept) < 4 or _coverage(source[mask.ravel() == 1], reference.points) < MIN_COVERAGE:
        return empty
    (x1, y1), (x2, y2) = kept.min(axis=0), kept.max(axis=0)
    return Match(len(kept), total, (float(x1), float(y1), float(x2), float(y2)))


def _coverage(matched: np.ndarray, everything: np.ndarray) -> float:
    """Parte da referência coberta pelos pontos confirmados.

    Um texto ou ícone repetido (menu, marca-d'água) gera muitos pontos em um
    canto só. Sem este filtro, ele bastaria para "reconhecer" a arma. Os
    percentis impedem que um único ponto distante mascare a concentração.
    """

    def spread(points: np.ndarray) -> float:
        low, high = np.percentile(points, (10, 90), axis=0)
        return float(np.prod(high - low))

    area = spread(everything)
    return spread(matched) / area if area else 0.0


def _plausible(matrix: np.ndarray, size: tuple[int, int]) -> bool:
    """Descarta transformações que viram, dobram ou esmagam a referência."""
    width, height = size
    corners = np.float32([[0, 0], [width, 0], [width, height], [0, height]]).reshape(-1, 1, 2)
    projected = cv2.perspectiveTransform(corners, matrix).reshape(-1, 2)
    if not np.isfinite(projected).all() or not cv2.isContourConvex(projected.astype(np.float32)):
        return False
    ratio = cv2.contourArea(projected.astype(np.float32), oriented=True) / (width * height)
    return 0.005 < ratio < 200


def overlap(a: tuple, b: tuple) -> float:
    """Interseção dividida pela menor das duas áreas."""
    width = min(a[2], b[2]) - max(a[0], b[0])
    height = min(a[3], b[3]) - max(a[1], b[1])
    if width <= 0 or height <= 0:
        return 0.0
    smaller = min((r[2] - r[0]) * (r[3] - r[1]) for r in (a, b))
    return width * height / smaller if smaller > 0 else 0.0


class FeatureCache:
    """Guarda os pontos das referências: recalcular a cada análise seria lento."""

    def __init__(self, capacity: int = 256) -> None:
        self._items: OrderedDict[str, Features] = OrderedDict()
        self._capacity = capacity
        self._lock = Lock()

    def get(self, key: str, load: Callable[[], np.ndarray]) -> Features:
        with self._lock:
            if key in self._items:
                self._items.move_to_end(key)
                return self._items[key]
        features = extract(load())
        with self._lock:
            self._items[key] = features
            while len(self._items) > self._capacity:
                self._items.popitem(last=False)
        return features
