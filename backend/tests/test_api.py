"""API: armas, perfis, seleção, configurações e erros."""

import pytest


def make(client, weapon, **extra):
    response = client.post("/api/profiles", json={"weapon_id": weapon["id"], **extra})
    assert response.status_code == 201, response.text
    return response.json()


# --- perfis ---------------------------------------------------------------


def test_profile_has_all_fields(client, weapon):
    ash = next(o for o in weapon["operators"] if o["name"] == "Ash")
    p = make(client, weapon, operator_id=ash["id"], x=1.5, y=-2, notes="teste")
    assert (p["weapon_name"], p["operator_name"], p["category"]) == (
        "R4-C", "Ash", "Rifle de assalto",
    )
    assert (p["x"], p["y"], p["notes"]) == (1.5, -2, "teste")
    assert p["created_at"] == p["updated_at"]


@pytest.mark.parametrize("value", [0, 12, -12, 0.001, -3.75, 1_000_000])
def test_axes_accept_positive_negative_and_decimal(client, weapon, value):
    p = make(client, weapon, x=value, y=-value)
    assert (p["x"], p["y"]) == (value, -value)


@pytest.mark.parametrize("value", ["abc", "", None, True, 1_000_001, "1.5"])
def test_axes_reject_invalid_values(client, weapon, value):
    r = client.post("/api/profiles", json={"weapon_id": weapon["id"], "x": value})
    assert r.status_code == 422
    assert "x" in r.json()["error"]["details"]["fields"]


@pytest.mark.parametrize("raw", ["NaN", "Infinity", "-Infinity", "1e999"])
def test_axes_reject_non_finite(client, weapon, raw):
    r = client.post(
        "/api/profiles",
        content=f'{{"weapon_id": {weapon["id"]}, "x": {raw}}}',
        headers={"content-type": "application/json"},
    )
    assert r.status_code == 422


def test_axes_change_independently(client, weapon):
    p = make(client, weapon, x=1, y=2)
    updated = client.patch(f"/api/profiles/{p['id']}", json={"x": 9.5}).json()
    assert (updated["x"], updated["y"]) == (9.5, 2)
    assert updated["updated_at"] >= p["updated_at"]
    updated = client.patch(f"/api/profiles/{p['id']}", json={"y": -4}).json()
    assert (updated["x"], updated["y"]) == (9.5, -4)


def test_unchanged_save_keeps_modified_date(client, weapon):
    p = make(client, weapon, x=1)
    assert client.patch(f"/api/profiles/{p['id']}", json={"x": 1}).json() == p


def test_operator_must_use_the_weapon(client, weapon):
    fuze = next(o for o in client.get("/api/operators").json() if o["name"] == "Fuze")
    r = client.post("/api/profiles", json={"weapon_id": weapon["id"], "operator_id": fuze["id"]})
    assert r.status_code == 400
    p = make(client, weapon)
    r = client.patch(f"/api/profiles/{p['id']}", json={"operator_id": fuze["id"]})
    assert r.status_code == 400


def test_operator_can_be_cleared(client, weapon):
    p = make(client, weapon, operator_id=weapon["operators"][0]["id"])
    r = client.patch(f"/api/profiles/{p['id']}", json={"operator_id": None})
    assert r.json()["operator_id"] is None


def test_duplicate_is_independent(client, weapon):
    p = make(client, weapon, label="A" * 60, x=3, y=4, notes="n")
    copy = client.post(f"/api/profiles/{p['id']}/duplicate").json()
    assert copy["id"] != p["id"] and (copy["x"], copy["y"], copy["notes"]) == (3, 4, "n")
    assert copy["label"].endswith("(cópia)") and len(copy["label"]) == 60
    client.patch(f"/api/profiles/{copy['id']}", json={"x": 0})
    assert client.get(f"/api/profiles/{p['id']}").json()["x"] == 3


def test_delete(client, weapon):
    p = make(client, weapon)
    assert client.delete(f"/api/profiles/{p['id']}").status_code == 204
    assert client.get(f"/api/profiles/{p['id']}").status_code == 404
    assert client.delete(f"/api/profiles/{p['id']}").status_code == 404


def test_search_and_filters(client, weapon):
    ak = client.get("/api/weapons", params={"search": "AK-12"}).json()[0]
    a = make(client, weapon, notes="Configuração de treino")
    b = make(client, ak, label="ranked", operator_id=ak["operators"][0]["id"])

    def ids(**params):
        return [p["id"] for p in client.get("/api/profiles", params=params).json()]

    assert ids(search="CONFIGURACAO") == [a["id"]]
    assert ids(search="r4c") == [a["id"]]
    assert ids(search="ranked") == [b["id"]]
    assert ids(operator_id=ak["operators"][0]["id"]) == [b["id"]]
    assert ids(weapon_id=ak["id"]) == [b["id"]]
    assert ids(category="Pistola") == []
    assert ids(search="%") == ids(search="' OR 1=1 --") == []
    assert ids() == [b["id"], a["id"]]


# --- armas ----------------------------------------------------------------


def test_weapon_crud(client):
    body = {"name": "Minha Arma", "category": "Teste", "operators": ["Ash", "ash", "Novo Op"]}
    w = client.post("/api/weapons", json=body).json()
    assert [o["name"] for o in w["operators"]] == ["Ash", "Novo Op"]
    assert "Novo Op" in [o["name"] for o in client.get("/api/operators").json()]
    assert "Teste" in client.get("/api/categories").json()
    w = client.put(f"/api/weapons/{w['id']}", json={**body, "name": "Outra", "operators": []}).json()
    assert (w["name"], w["operators"]) == ("Outra", [])
    assert client.delete(f"/api/weapons/{w['id']}").status_code == 204


def test_duplicate_weapon_name_conflicts(client):
    r = client.post("/api/weapons", json={"name": "r4 c", "category": "x"})
    assert r.status_code == 409


@pytest.mark.parametrize("name", ["", "   ", "---", "x" * 81])
def test_invalid_weapon_name(client, name):
    r = client.post("/api/weapons", json={"name": name, "category": "x"})
    assert r.status_code == 422


def test_weapon_with_profiles_is_protected(client, weapon):
    p = make(client, weapon)
    r = client.delete(f"/api/weapons/{weapon['id']}")
    assert r.status_code == 409 and r.json()["error"]["details"]["profile_count"] == 1
    client.delete(f"/api/profiles/{p['id']}")
    assert client.delete(f"/api/weapons/{weapon['id']}").status_code == 204


def test_search_ignores_accents(client):
    names = [w["name"] for w in client.get("/api/weapons", params={"search": "nokk"}).json()]
    assert "FMG-9" in names


# --- seleção, dashboard, configurações -------------------------------------


def test_selection_follows_profiles(client, weapon):
    s = client.put("/api/selection", json={"weapon_id": weapon["id"]}).json()
    assert s["weapon"]["name"] == "R4-C" and s["profile"] is None
    old, new = make(client, weapon, x=1), make(client, weapon, x=2)
    assert client.get("/api/selection").json()["profile"]["id"] == new["id"]
    client.put("/api/selection", json={"profile_id": old["id"]})
    assert client.get("/api/selection").json()["profile"]["id"] == old["id"]
    client.delete(f"/api/profiles/{old['id']}")
    assert client.get("/api/selection").json()["profile"]["id"] == new["id"]
    client.delete(f"/api/profiles/{new['id']}")
    client.delete(f"/api/weapons/{weapon['id']}")
    assert client.get("/api/selection").json() == {"weapon": None, "profile": None}


def test_dashboard(client, weapon):
    for i in range(8):
        make(client, weapon, x=i)
    d = client.get("/api/dashboard").json()
    assert d["profile_count"] == 8 and d["configured_weapons"] == 1
    assert [p["x"] for p in d["recent_profiles"]] == [7, 6, 5, 4, 3, 2]


def test_settings_validate_and_reset(client):
    assert client.patch("/api/settings", json={"min_inliers": 3}).status_code == 422
    assert client.patch("/api/settings", json={"other": 3}).status_code == 422
    assert client.patch("/api/settings", json={"min_inliers": 30}).json()["min_inliers"] == 30
    assert client.delete("/api/settings").json()["min_inliers"] == 15


def test_status_reports_modules(client):
    s = client.get("/api/status").json()
    assert s["database"]["state"] == "ready"
    assert s["analyzer"]["yolo"]["state"] == "pending"


def test_status_survives_broken_database(client, data_dir):
    for extra in ("-wal", "-shm"):
        (data_dir / f"nexus.db{extra}").unlink(missing_ok=True)
    (data_dir / "nexus.db").write_bytes(b"lixo" * 5000)
    r = client.get("/api/status")
    assert r.status_code == 200 and r.json()["database"]["state"] == "error"


# --- acesso ----------------------------------------------------------------


def test_other_sites_are_blocked(client):
    assert client.get("/api/status", headers={"origin": "https://site.com"}).status_code == 403
    assert client.get("/api/status", headers={"host": "site.com"}).status_code == 403
    assert client.get("/api/status", headers={"origin": "null"}).status_code == 403
    assert client.get("/api/status", headers={"origin": "http://127.0.0.1:1"}).status_code == 200


def test_unknown_endpoint_is_json_404(client):
    r = client.get("/api/nada")
    assert r.status_code == 404 and r.json()["error"]["code"] == "not_found"
