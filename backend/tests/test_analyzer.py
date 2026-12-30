"""Analisador: imagens inválidas, referências, demonstração e YOLO."""

import cv2
import numpy as np
import onnx
import pytest
from conftest import noise, png, upload
from onnx import TensorProto, helper

from nexus import config


def analyze(client, image_id):
    r = client.post("/api/analyze", json={"image_id": image_id})
    assert r.status_code == 200, r.text
    return r.json()


def reference(client, image, weapon_id):
    item = upload(client, image).json()
    r = client.put(f"/api/images/{item['id']}/reference", json={"weapon_id": weapon_id})
    assert r.status_code == 200
    return r.json()


# --- importação --------------------------------------------------------------


@pytest.mark.parametrize("extension", [".png", ".jpg", ".webp", ".bmp"])
def test_accepts_common_formats(client, extension):
    data = cv2.imencode(extension, noise())[1].tobytes()
    r = upload(client, data, "a" + extension)
    assert r.status_code == 201 and (r.json()["width"], r.json()["height"]) == (300, 200)


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"isto nao e uma imagem",
        b"<svg xmlns='http://www.w3.org/2000/svg'><script/></svg>",
        b"\x89PNG\r\n\x1a\n" + b"\0" * 100,
        png(noise())[:200],
        png(noise(size=(16, 300))),
    ],
    ids=["vazio", "texto", "svg", "cabecalho-falso", "cortado", "pequeno"],
)
def test_rejects_invalid_images(client, data_dir, data):
    r = upload(client, data)
    assert r.status_code == 422 and r.json()["error"]["message"]
    assert client.get("/api/images").json() == []
    assert list((data_dir / "images").iterdir()) == []


def test_rejects_too_large_file(client, monkeypatch):
    monkeypatch.setattr(config, "MAX_IMAGE_BYTES", 1000)
    assert upload(client, noise()).status_code == 413


def test_rejects_decompression_bomb(client):
    bomb = png(np.zeros((8000, 8000), np.uint8))
    assert len(bomb) < 1_000_000
    assert upload(client, bomb).status_code == 422


def test_file_name_cannot_escape_folder(client, data_dir):
    item = upload(client, noise(), "..\\..\\fora/../../x.png").json()
    assert item["name"] == "x.png"
    assert (data_dir / "images" / item["file"]).exists()


def test_missing_file_is_reported(client, data_dir):
    item = upload(client, noise()).json()
    (data_dir / "images" / item["file"]).unlink()
    assert client.get(f"/api/images/{item['id']}/file").status_code == 404
    assert client.post("/api/analyze", json={"image_id": item["id"]}).status_code == 422


def test_delete_image_removes_file(client, data_dir):
    item = upload(client, noise()).json()
    assert client.delete(f"/api/images/{item['id']}").status_code == 204
    assert list((data_dir / "images").iterdir()) == []


def test_crop(client):
    item = upload(client, noise()).json()
    url = f"/api/images/{item['id']}/crop"
    cut = client.post(url, json={"x": 250, "y": 10, "width": 400, "height": 100}).json()
    assert (cut["width"], cut["height"]) == (50, 100)
    tiny = client.post(url, json={"x": 0, "y": 0, "width": 5, "height": 5})
    assert tiny.status_code == 422
    assert client.post(url, json={"x": -5, "y": 0, "width": 50, "height": 50}).status_code == 422


# --- comparação ----------------------------------------------------------------


def test_nothing_is_invented_without_model_or_references(client):
    r = analyze(client, upload(client, noise()).json()["id"])
    assert r["identified"] == []
    assert r["yolo"]["state"] == "pending" and r["comparison"]["state"] == "no_references"


def test_recognizes_transformed_reference_and_returns_profile(client, weapon):
    art = noise(1, (300, 500))
    reference(client, art, weapon["id"])
    profile = client.post("/api/profiles", json={"weapon_id": weapon["id"], "x": 5}).json()
    matrix = cv2.getRotationMatrix2D((250, 150), 20, 0.8)
    scene = cv2.warpAffine(art, matrix, (700, 500), borderValue=(60, 60, 60))
    r = analyze(client, upload(client, scene).json()["id"])
    assert [i["weapon"]["name"] for i in r["identified"]] == ["R4-C"]
    assert r["identified"][0]["profiles"] == [profile]
    assert 0 < r["identified"][0]["similarity"] <= 1


def test_different_and_blank_images_do_not_match(client, weapon):
    reference(client, noise(1, (300, 500)), weapon["id"])
    for image in (noise(2, (300, 500)), np.full((300, 500, 3), 90, np.uint8)):
        r = analyze(client, upload(client, image).json()["id"])
        assert r["identified"] == [] and r["comparison"]["state"] == "no_match"


def test_shared_corner_text_is_not_a_match(client, weapon):
    def tagged(seed):
        image = noise(seed, (500, 900))
        cv2.putText(image, "MENU LOADOUT", (20, 480), 0, 1.2, (255, 255, 255), 3)
        return image

    reference(client, tagged(1), weapon["id"])
    r = analyze(client, upload(client, tagged(2)).json()["id"])
    assert r["identified"] == []


def test_same_art_for_two_weapons_is_ambiguous(client, weapon):
    other = client.get("/api/weapons", params={"search": "AK-12"}).json()[0]
    art = noise(1, (300, 500))
    reference(client, art, weapon["id"])
    reference(client, art, other["id"])
    r = analyze(client, upload(client, art).json()["id"])
    assert len(r["identified"]) == 1 and r["identified"][0]["ambiguous_with"]


def test_reference_is_not_compared_with_itself(client, weapon):
    item = reference(client, noise(1), weapon["id"])
    assert analyze(client, item["id"])["comparison"]["state"] == "no_references"


def test_unlinking_reference(client, weapon):
    item = reference(client, noise(1), weapon["id"])
    r = client.put(f"/api/images/{item['id']}/reference", json={"weapon_id": None}).json()
    assert (r["is_reference"], r["weapon_id"]) == (False, None)


# --- demonstração ----------------------------------------------------------------


def test_demo_results_are_correct_and_removable(client, data_dir):
    client.post("/api/demo")
    client.post("/api/demo")  # repetir não duplica
    items = client.get("/api/images").json()
    assert len(items) == 6 and all(i["is_demo"] and "DEMO" in i["name"] for i in items)
    found = {
        i["name"].split(" - ")[0]: {x["weapon"]["name"] for x in analyze(client, i["id"])["identified"]}
        for i in items
        if not i["is_reference"]
    }
    assert found == {
        "DEMO teste 1": {"DEMO Bravo"},
        "DEMO teste 2": {"DEMO Alfa", "DEMO Charlie"},
        "DEMO teste 3": set(),
    }
    mine = upload(client, noise()).json()
    demo_weapon = client.get("/api/weapons", params={"search": "demo alfa"}).json()[0]
    client.post("/api/profiles", json={"weapon_id": demo_weapon["id"]})
    client.put(f"/api/images/{mine['id']}/reference", json={"weapon_id": demo_weapon["id"]})
    assert client.delete("/api/demo").status_code == 204
    left = client.get("/api/images").json()
    assert [i["id"] for i in left] == [mine["id"]] and not left[0]["is_reference"]
    assert not any(w["is_demo"] for w in client.get("/api/weapons").json())
    assert len(list((data_dir / "images").iterdir())) == 1
    assert client.get("/api/profiles").json() == []


# --- YOLO ------------------------------------------------------------------------


def fake_yolo(path, output, names, task="detect"):
    """Modelo ONNX mínimo que devolve sempre a mesma saída."""
    output = np.array(output, np.float32)
    nodes = [
        helper.make_node("ReduceSum", ["images"], ["sum"], keepdims=0),
        helper.make_node("Mul", ["sum", "zero"], ["nothing"]),
        helper.make_node("Add", ["fixed", "nothing"], ["output0"]),
    ]
    graph = helper.make_graph(
        nodes, "g",
        [helper.make_tensor_value_info("images", TensorProto.FLOAT, [1, 3, 640, 640])],
        [helper.make_tensor_value_info("output0", TensorProto.FLOAT, output.shape)],
        [
            helper.make_tensor("zero", TensorProto.FLOAT, [], [0.0]),
            helper.make_tensor("fixed", TensorProto.FLOAT, output.shape, output.ravel()),
        ],
    )
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 13)])
    model.ir_version = 8
    if names is not None:
        helper.set_model_props(model, {"names": repr(names), "task": task})
    onnx.save(model, path)
    return path.read_bytes()


def send_model(client, data, name="best.onnx"):
    return client.post("/api/model", files={"file": (name, data)})


def test_yolo_detections_are_mapped_to_library(client, tmp_path, weapon):
    # Duas caixas repetidas da classe 0, uma fraca e uma de classe desconhecida.
    columns = [
        [320, 320, 100, 50, 0.9, 0.0],
        [322, 321, 100, 50, 0.8, 0.0],
        [100, 300, 40, 40, 0.3, 0.0],
        [500, 300, 40, 40, 0.0, 0.7],
    ]
    data = fake_yolo(tmp_path / "m.onnx", np.array(columns).T[None], {0: "r4_c", 1: "drone"})
    info = send_model(client, data).json()
    assert info["state"] == "ready" and info["unknown_classes"] == ["drone"]
    r = analyze(client, upload(client, np.zeros((360, 640, 3), np.uint8)).json()["id"])
    detections = r["yolo"]["detections"]
    assert [(d["class_name"], d["weapon_id"]) for d in detections] == [
        ("r4_c", weapon["id"]), ("drone", None),
    ]
    # A borda cinza de 140 px do letterbox foi descontada.
    assert detections[0]["box"] == pytest.approx([270, 155, 370, 205])
    assert r["identified"][0]["yolo_confidence"] == pytest.approx(0.9)


def test_yolo_end_to_end_layout(client, tmp_path):
    rows = [[[10, 200, 60, 300, 0.95, 0], [0, 0, 5, 5, 0.1, 0]]]
    assert send_model(client, fake_yolo(tmp_path / "m.onnx", rows, ["R4-C"])).status_code == 200
    r = analyze(client, upload(client, np.zeros((640, 640, 3), np.uint8)).json()["id"])
    assert r["yolo"]["detections"][0]["box"] == pytest.approx([10, 200, 60, 300])


def test_yolo_classifier(client, tmp_path):
    data = fake_yolo(tmp_path / "m.onnx", [[0.1, 0.9]], ["AK-12", "R4-C"], "classify")
    assert send_model(client, data).status_code == 200
    item = upload(client, noise(size=(50, 1500))).json()
    assert analyze(client, item["id"])["identified"][0]["weapon"]["name"] == "R4-C"
    client.patch("/api/settings", json={"yolo_confidence": 0.95})
    assert analyze(client, item["id"])["identified"] == []


def test_invalid_models_are_refused_and_keep_the_current_one(client, tmp_path, data_dir):
    good = fake_yolo(tmp_path / "m.onnx", [[0.1, 0.9]], ["a", "b"], "classify")
    send_model(client, good)
    for data, name in [
        (b"lixo", "x.onnx"),
        (good, "x.pt"),
        (fake_yolo(tmp_path / "n.onnx", [[0.1, 0.9]], None), "x.onnx"),
        (fake_yolo(tmp_path / "s.onnx", [[0.1, 0.9]], ["a"], "segment"), "x.onnx"),
        (fake_yolo(tmp_path / "o.onnx", np.zeros((1, 9, 4)), ["a", "b"]), "x.onnx"),
    ]:
        assert send_model(client, data, name).status_code == 422
    assert client.get("/api/model").json()["state"] == "ready"
    assert [f.name for f in (data_dir / "models").iterdir()] == ["weapons.onnx"]
    assert client.delete("/api/model").json()["state"] == "pending"


def test_corrupted_installed_model_shows_error(tmp_path):
    from nexus.services.detector import Detector

    path = tmp_path / "weapons.onnx"
    path.write_bytes(b"lixo")
    assert Detector(path).status["state"] == "error"
