"""Caminhos e limites da aplicação.

Os dados do usuário ficam fora da pasta do programa, para sobreviver a
atualizações. A variável NEXUS_DATA_DIR troca o local (usada nos testes).
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

MAX_IMAGE_BYTES = 20 * 1024 * 1024
MAX_IMAGE_PIXELS = 50_000_000
MIN_IMAGE_SIDE = 32
MAX_MODEL_BYTES = 500 * 1024 * 1024

# O OpenCV lê este limite ao ser importado: protege contra imagens minúsculas
# em disco que viram gigabytes na memória.
os.environ.setdefault("OPENCV_IO_MAX_IMAGE_PIXELS", str(MAX_IMAGE_PIXELS))


def _default_data_dir() -> Path:
    if custom := os.environ.get("NEXUS_DATA_DIR"):
        return Path(custom)
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return base / "NexusR6"


def _frontend_dir() -> Path:
    # Dentro do executável, o PyInstaller extrai os arquivos em sys._MEIPASS.
    if bundle := getattr(sys, "_MEIPASS", None):
        return Path(bundle) / "frontend_dist"
    return Path(__file__).resolve().parents[2] / "frontend" / "dist"


@dataclass(frozen=True)
class Paths:
    data: Path
    frontend: Path

    @property
    def database(self) -> Path:
        return self.data / "nexus.db"

    @property
    def images(self) -> Path:
        return self.data / "images"

    @property
    def model(self) -> Path:
        return self.data / "models" / "weapons.onnx"

    @property
    def backups(self) -> Path:
        return self.data / "backups"

    def ensure(self) -> "Paths":
        for folder in (self.data, self.images, self.model.parent, self.backups):
            folder.mkdir(parents=True, exist_ok=True)
        return self


def load_paths(data_dir: Path | None = None) -> Paths:
    return Paths(data=data_dir or _default_data_dir(), frontend=_frontend_dir())
