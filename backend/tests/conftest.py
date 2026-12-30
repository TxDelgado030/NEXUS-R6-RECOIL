import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nexus import config  # noqa: E402, F401  (antes do cv2: define o limite de pixels)
import cv2  # noqa: E402
import numpy as np  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from nexus.main import create_app  # noqa: E402


@pytest.fixture
def data_dir(tmp_path):
    return tmp_path / "dados com acentuação"


@pytest.fixture
def client(data_dir):
    with TestClient(create_app(data_dir)) as c:
        yield c


@pytest.fixture
def weapon(client):
    """R4-C, com a operadora Ash."""
    return client.get("/api/weapons", params={"search": "r4c"}).json()[0]


def png(image) -> bytes:
    return cv2.imencode(".png", image)[1].tobytes()


def noise(seed=0, size=(200, 300)):
    """Textura aleatória com manchas grandes o bastante para o SIFT."""
    small = np.random.default_rng(seed).integers(0, 255, (size[0] // 8, size[1] // 8, 3), np.uint8)
    return cv2.resize(small, (size[1], size[0]), interpolation=cv2.INTER_CUBIC)


def upload(client, image, name="foto.png"):
    data = image if isinstance(image, bytes) else png(image)
    return client.post("/api/images", files={"file": (name, data)})
