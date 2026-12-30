"""Preferências e seleção atual, guardadas como pares chave/JSON."""

from __future__ import annotations

import json
import sqlite3

from ..errors import NexusError
from ..schemas import SelectionIn, SettingsPatch
from . import profiles, weapons


def _read(conn: sqlite3.Connection, key: str) -> object:
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return json.loads(row[0]) if row else None


def _write(conn: sqlite3.Connection, key: str, value: object) -> None:
    conn.execute(
        "INSERT INTO settings VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, json.dumps(value)),
    )


def get_all(conn: sqlite3.Connection) -> dict:
    defaults = SettingsPatch().model_dump()
    stored = {key: _read(conn, key) for key in defaults}
    return {k: defaults[k] if stored[k] is None else stored[k] for k in defaults}


def update(conn: sqlite3.Connection, patch: SettingsPatch) -> dict:
    for key, value in patch.model_dump(exclude_unset=True).items():
        _write(conn, key, value)
    return get_all(conn)


def reset(conn: sqlite3.Connection) -> dict:
    for key in SettingsPatch.model_fields:
        conn.execute("DELETE FROM settings WHERE key = ?", (key,))
    return get_all(conn)


def get_selection(conn: sqlite3.Connection) -> dict:
    """Arma selecionada e o perfil dela.

    Sem perfil escolhido (ou se ele foi excluído), vale o editado por último.
    """
    saved = _read(conn, "selection") or {}
    weapon_id = saved.get("weapon_id")
    if weapon_id is None or not conn.execute(
        "SELECT 1 FROM weapons WHERE id = ?", (weapon_id,)
    ).fetchone():
        return {"weapon": None, "profile": None}
    options = profiles.list_all(conn, weapon_id=weapon_id)
    chosen = next((p for p in options if p["id"] == saved.get("profile_id")), None)
    return {
        "weapon": weapons.get(conn, weapon_id),
        "profile": chosen or (options[0] if options else None),
    }


def set_selection(conn: sqlite3.Connection, data: SelectionIn) -> dict:
    weapon_id = data.weapon_id
    if data.profile_id is not None:
        profile = profiles.get(conn, data.profile_id)
        if weapon_id not in (None, profile["weapon_id"]):
            raise NexusError("O perfil não pertence à arma informada.")
        weapon_id = profile["weapon_id"]
    if weapon_id is not None:
        weapons.get(conn, weapon_id)
    _write(conn, "selection", {"weapon_id": weapon_id, "profile_id": data.profile_id})
    return get_selection(conn)
