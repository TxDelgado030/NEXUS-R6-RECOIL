"""Valida, guarda e lê arquivos de imagem.

O nome enviado pelo usuário serve só para exibição. No disco, o arquivo
recebe um nome aleatório, o que elimina colisões e truques com caminhos.
"""

from __future__ import annotations

import uuid
from pathlib import Path

from .. import config  # precisa vir antes do cv2: define o limite de pixels
import cv2
import numpy as np

from ..errors import InvalidImage, TooLarge


def _extension(data: bytes) -> str | None:
    """Formato real, pela assinatura do arquivo (a extensão pode mentir)."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    if data.startswith(b"BM"):
        return ".bmp"
    return None


def decode(data: bytes) -> np.ndarray:
    try:
        image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    except cv2.error as exc:
        raise InvalidImage(
            f"Imagem grande demais ou corrompida (limite: {config.MAX_IMAGE_PIXELS // 10**6} "
            "megapixels)."
        ) from exc
    if image is None:
        raise InvalidImage("O arquivo está corrompido e não pôde ser lido.")
    return image


def save(folder: Path, data: bytes) -> tuple[str, int, int]:
    """Grava a imagem e devolve (arquivo, largura, altura)."""
    if not data:
        raise InvalidImage("O arquivo está vazio.")
    if len(data) > config.MAX_IMAGE_BYTES:
        raise TooLarge(f"A imagem passa de {config.MAX_IMAGE_BYTES // 2**20} MB.")
    extension = _extension(data)
    if extension is None:
        raise InvalidImage("Formato não aceito. Use PNG, JPG, WEBP ou BMP.")
    height, width = decode(data).shape[:2]
    if min(width, height) < config.MIN_IMAGE_SIDE:
        raise InvalidImage(f"Imagem pequena demais (mínimo {config.MIN_IMAGE_SIDE} px por lado).")
    return _write(folder, data, extension), width, height


def _write(folder: Path, data: bytes, extension: str) -> str:
    file = f"{uuid.uuid4().hex}{extension}"
    (folder / file).write_bytes(data)
    return file


def load(folder: Path, file: str) -> np.ndarray:
    try:
        # read_bytes + imdecode em vez de imread: funciona com acentos no Windows.
        data = (folder / file).read_bytes()
    except OSError as exc:
        raise InvalidImage("O arquivo desta imagem não está mais no disco.") from exc
    return decode(data)


def crop(folder: Path, file: str, x: int, y: int, width: int, height: int) -> tuple[str, int, int]:
    piece = load(folder, file)[y : y + height, x : x + width]
    if min(piece.shape[:2]) < config.MIN_IMAGE_SIDE:
        raise InvalidImage(f"Recorte pequeno demais (mínimo {config.MIN_IMAGE_SIDE} px por lado).")
    ok, buffer = cv2.imencode(".png", piece)
    if not ok:
        raise InvalidImage("Não foi possível gravar o recorte.")
    return _write(folder, buffer.tobytes(), ".png"), piece.shape[1], piece.shape[0]


def remove(folder: Path, file: str) -> None:
    (folder / file).unlink(missing_ok=True)
