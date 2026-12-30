"""Metadados das imagens importadas (os arquivos ficam em disco)."""

from __future__ import annotations

import sqlite3

from ..db import now
from ..errors import NotFound

_SELECT = """
SELECT i.id, i.file, i.name, i.width, i.height, i.is_reference, i.weapon_id,
       w.name AS weapon_name, i.is_demo, i.created_at
FROM images i LEFT JOIN weapons w ON w.id = i.weapon_id
"""


def _row(row: sqlite3.Row) -> dict:
    return {**dict(row), "is_reference": bool(row["is_reference"]), "is_demo": bool(row["is_demo"])}


def list_all(conn: sqlite3.Connection, reference: bool | None = None) -> list[dict]:
    where, args = "", ()
    if reference is not None:
        where, args = "WHERE i.is_reference = ?", (reference,)
    return [_row(r) for r in conn.execute(f"{_SELECT} {where} ORDER BY i.id DESC", args)]


def get(conn: sqlite3.Connection, image_id: int) -> dict:
    row = conn.execute(f"{_SELECT} WHERE i.id = ?", (image_id,)).fetchone()
    if row is None:
        raise NotFound("Imagem não encontrada.")
    return _row(row)


def add(
    conn: sqlite3.Connection,
    *,
    file: str,
    name: str,
    width: int,
    height: int,
    weapon_id: int | None = None,
    demo: bool = False,
) -> dict:
    cursor = conn.execute(
        "INSERT INTO images (file, name, width, height, is_reference, weapon_id, is_demo, "
        "created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (file, name, width, height, weapon_id is not None, weapon_id, demo, now()),
    )
    return get(conn, cursor.lastrowid)


def set_reference(conn: sqlite3.Connection, image_id: int, weapon_id: int | None) -> dict:
    """Vincula a imagem a uma arma (vira referência) ou desfaz o vínculo."""
    get(conn, image_id)
    if weapon_id is not None and not conn.execute(
        "SELECT 1 FROM weapons WHERE id = ?", (weapon_id,)
    ).fetchone():
        raise NotFound("Arma não encontrada.")
    conn.execute(
        "UPDATE images SET is_reference = ?, weapon_id = ? WHERE id = ?",
        (weapon_id is not None, weapon_id, image_id),
    )
    return get(conn, image_id)


def delete(conn: sqlite3.Connection, image_id: int) -> dict:
    image = get(conn, image_id)
    conn.execute("DELETE FROM images WHERE id = ?", (image_id,))
    return image
