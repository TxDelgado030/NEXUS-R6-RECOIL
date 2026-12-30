"""Banco: esquema, carga inicial, integridade e persistência."""

import sqlite3

import pytest
from conftest import noise, upload
from fastapi.testclient import TestClient

from nexus.db import Database, fold, load_seed, slugify
from nexus.main import create_app


def test_seed_loads_every_weapon_once(client):
    seed = load_seed()["weapons"]
    names = [w["name"] for w in client.get("/api/weapons").json()]
    assert len(names) == len(seed) == len(set(names))
    assert len({slugify(w["name"]) for w in seed}) == len(seed)
    assert all(w["operators"] for w in seed)


def test_text_normalization():
    assert fold("NØKK") == "nokk"
    assert fold("Capitão") == "capitao"
    assert slugify("Spear .308") == "spear308"


def test_everything_survives_restart(data_dir):
    with TestClient(create_app(data_dir)) as first:
        weapon = first.get("/api/weapons").json()[0]
        profile = first.post(
            "/api/profiles", json={"weapon_id": weapon["id"], "x": -1.25, "y": 0.1, "notes": "çã"}
        ).json()
        first.put("/api/selection", json={"profile_id": profile["id"]})
        first.patch("/api/settings", json={"autosave_ms": 900})
        image = upload(first, noise()).json()
    with TestClient(create_app(data_dir)) as second:
        assert second.get(f"/api/profiles/{profile['id']}").json() == profile
        assert second.get("/api/selection").json()["profile"] == profile
        assert second.get("/api/settings").json()["autosave_ms"] == 900
        assert second.get(f"/api/images/{image['id']}/file").status_code == 200


def test_deleted_weapon_does_not_come_back_until_restored(data_dir):
    with TestClient(create_app(data_dir)) as c:
        weapon = c.get("/api/weapons").json()[0]
        assert c.delete(f"/api/weapons/{weapon['id']}").status_code == 204
    with TestClient(create_app(data_dir)) as c:
        assert weapon["name"] not in [w["name"] for w in c.get("/api/weapons").json()]
        assert c.post("/api/weapons/restore").json() == {"added": 1}
        assert c.post("/api/weapons/restore").json() == {"added": 0}


def test_failed_transaction_rolls_back(tmp_path):
    db = Database(tmp_path / "a.db")
    db.initialize()
    with pytest.raises(RuntimeError):
        with db.connect() as conn:
            conn.execute("DELETE FROM weapons")
            raise RuntimeError
    with db.connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM weapons").fetchone()[0] > 0


def test_foreign_keys_are_enforced(tmp_path):
    db = Database(tmp_path / "a.db")
    db.initialize()
    with pytest.raises(sqlite3.IntegrityError), db.connect() as conn:
        conn.execute(
            "INSERT INTO profiles (weapon_id, created_at, updated_at) VALUES (99999, '', '')"
        )


def test_newer_database_is_refused(tmp_path):
    db = Database(tmp_path / "a.db")
    with db.connect() as conn:
        conn.execute("PRAGMA user_version = 99")
    with pytest.raises(RuntimeError, match="versão mais nova"):
        db.initialize()


def test_backup_is_a_complete_copy(client, weapon):
    client.post("/api/profiles", json={"weapon_id": weapon["id"], "x": 7})
    path = client.post("/api/backup").json()["path"]
    copy = sqlite3.connect(path)
    assert copy.execute("SELECT x FROM profiles").fetchall() == [(7.0,)]
    copy.close()
