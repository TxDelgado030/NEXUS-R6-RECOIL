"""Material de demonstração.

São armas fictícias, desenhadas aqui mesmo, com a palavra DEMO na imagem. O
resultado da análise delas é real: passa pelo mesmo algoritmo das imagens do
usuário. Nenhuma arte do jogo é usada.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from .. import config  # noqa: F401
import cv2
import numpy as np

from ..repositories import images, profiles, weapons
from ..schemas import WeaponIn
from . import image_store

CATEGORY = "Demonstração"
WEAPONS = {"DEMO Alfa": 11, "DEMO Bravo": 23, "DEMO Charlie": 37}


def _draw_weapon(seed: int, size: tuple[int, int] = (900, 420)) -> np.ndarray:
    """Silhueta fictícia com detalhes sorteados a partir da semente."""
    rng = np.random.default_rng(seed)
    width, height = size
    canvas = np.full((height, width, 3), (44, 38, 33), np.uint8)
    body = tuple(int(v) for v in rng.integers(85, 150, 3))
    dark = tuple(int(v * 0.55) for v in body)
    light = tuple(int(min(255, v * 1.5)) for v in body)

    def shape(points, color):
        contour = np.array(points, np.int32)
        cv2.fillPoly(canvas, [contour], color, cv2.LINE_AA)
        cv2.polylines(canvas, [contour], True, light, 2, cv2.LINE_AA)

    def pick(low: int, high: int) -> int:
        return int(rng.integers(low, high))

    # Cada parte tem proporções sorteadas, para as armas não compartilharem cantos.
    mid, top, low = pick(150, 200), pick(24, 58), pick(34, 75)
    start, end = pick(230, 320), pick(520, 640)
    muzzle, stock = pick(700, 880), pick(30, 150)
    bore = pick(8, 22)
    shape([(end, mid - bore), (muzzle, mid - bore + pick(0, 6)), (muzzle, mid + bore),
           (end, mid + bore + pick(0, 12))], dark)
    shape([(stock, mid - pick(0, 40)), (start, mid - top // 2), (start, mid + low // 2),
           (stock + pick(0, 40), mid + pick(50, 120))], dark)
    lean, depth, feed = pick(-60, 70), pick(80, 200), pick(start + 110, end - 70)
    shape([(feed, mid + low), (feed + pick(45, 90), mid + low),
           (feed + pick(45, 90) + lean, mid + low + depth), (feed + lean, mid + low + depth)],
          light)
    slant, handle = pick(-55, -10), pick(70, 120)
    shape([(start + 25, mid + low), (start + pick(65, 95), mid + low),
           (start + 70 + slant, mid + low + handle), (start + 20 + slant, mid + low + handle)],
          dark)
    shape([(start, mid - top + pick(0, 20)), (end, mid - top), (end, mid + low),
           (start, mid + low - pick(0, 20))], body)
    sight, wide, tall = pick(start + 20, end - 140), pick(40, 140), pick(25, 70)
    shape([(sight, mid - top), (sight + pick(5, 20), mid - top - tall),
           (sight + wide, mid - top - tall + pick(0, 15)), (sight + wide, mid - top)], dark)
    for _ in range(90):  # parafusos, ranhuras e marcas: o que o SIFT usa
        x, y = pick(start + 6, end - 6), pick(mid - top + 6, mid + low - 6)
        shade = tuple(int(v) for v in rng.integers(20, 235, 3))
        if rng.random() < 0.5:
            cv2.circle(canvas, (x, y), pick(2, 8), shade, -1, cv2.LINE_AA)
        else:
            tip = (x + pick(-24, 24), y + pick(-12, 12))
            cv2.line(canvas, (x, y), tip, shade, pick(1, 4), cv2.LINE_AA)
    return canvas


def _tag(image: np.ndarray, text: str, scale: float = 0.8) -> np.ndarray:
    cv2.putText(image, text, (18, image.shape[0] - 18), cv2.FONT_HERSHEY_SIMPLEX, scale,
                (255, 175, 90), 2, cv2.LINE_AA)
    return image


def _scene(seed: int, weapon_seeds: list[tuple[int, float, float, tuple[int, int]]]) -> np.ndarray:
    """Cenário fictício com armas giradas e redimensionadas."""
    rng = np.random.default_rng(seed)
    canvas = np.zeros((720, 1280, 3), np.uint8)
    canvas[:] = np.linspace(40, 85, 720, dtype=np.uint8)[:, None, None]
    for _ in range(70):
        x, y = int(rng.integers(0, 1280)), int(rng.integers(0, 720))
        w, h = int(rng.integers(20, 160)), int(rng.integers(20, 110))
        color = tuple(int(v) for v in rng.integers(35, 115, 3))
        cv2.rectangle(canvas, (x, y), (x + w, y + h), color, -1)
    for weapon_seed, angle, scale, (cx, cy) in weapon_seeds:
        art = _draw_weapon(weapon_seed)
        h, w = art.shape[:2]
        matrix = cv2.getRotationMatrix2D((w / 2, h / 2), angle, scale)
        matrix[:, 2] += (cx - w / 2, cy - h / 2)
        mask = cv2.warpAffine(np.full((h, w), 255, np.uint8), matrix, (1280, 720))
        warped = cv2.warpAffine(art, matrix, (1280, 720), flags=cv2.INTER_AREA)
        canvas[mask > 127] = warped[mask > 127]
    noisy = canvas.astype(np.int16) + rng.normal(0, 6, canvas.shape).astype(np.int16)
    return np.clip(noisy, 0, 255).astype(np.uint8)


def _store(conn, folder: Path, name: str, image: np.ndarray, weapon_id: int | None) -> None:
    ok, buffer = cv2.imencode(".png", image)
    assert ok
    file, width, height = image_store.save(folder, buffer.tobytes())
    images.add(conn, file=file, name=name, width=width, height=height, weapon_id=weapon_id,
               demo=True)


def is_installed(conn: sqlite3.Connection) -> bool:
    return conn.execute(
        "SELECT EXISTS (SELECT 1 FROM images WHERE is_demo = 1) "
        "OR EXISTS (SELECT 1 FROM weapons WHERE is_demo = 1)"
    ).fetchone()[0] == 1


def install(conn: sqlite3.Connection, folder: Path) -> None:
    if is_installed(conn):
        return
    for name, seed in WEAPONS.items():
        weapon = weapons.create(
            conn, WeaponIn(name=name, category=CATEGORY, operators=["Operador Demo"]), demo=True
        )
        _store(conn, folder, f"{name} - referência.png", _tag(_draw_weapon(seed), name),
               weapon["id"])
    a, b, c = WEAPONS.values()
    scenes = {
        "DEMO teste 1 - uma arma girada.png": [(b, 14, 0.8, (640, 330))],
        "DEMO teste 2 - duas armas.png": [(a, -8, 0.65, (360, 230)), (c, 6, 0.65, (900, 480))],
        "DEMO teste 3 - sem arma cadastrada.png": [(99, 5, 0.8, (640, 330))],
    }
    for index, (name, content) in enumerate(scenes.items()):
        _store(conn, folder, name, _tag(_scene(500 + index, content), "DEMO", 1.1), None)


def remove(conn: sqlite3.Connection) -> list[str]:
    """Apaga tudo da demonstração, inclusive perfis criados para armas DEMO.

    Devolve os arquivos a excluir do disco depois que a transação confirmar.
    """
    files = [r[0] for r in conn.execute("SELECT file FROM images WHERE is_demo = 1")]
    for profile in profiles.list_all(conn):
        if profile["is_demo"]:
            profiles.delete(conn, profile["id"])
    conn.execute("DELETE FROM images WHERE is_demo = 1")
    # Imagens do usuário vinculadas a uma arma DEMO deixam de ser referência.
    conn.execute(
        "UPDATE images SET is_reference = 0 WHERE weapon_id IN "
        "(SELECT id FROM weapons WHERE is_demo = 1)"
    )
    conn.execute("DELETE FROM weapons WHERE is_demo = 1")
    return files
