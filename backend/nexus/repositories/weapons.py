"""Armas e operadores."""

from __future__ import annotations

import sqlite3

from ..db import ensure_operator, fold, now, slugify
from ..errors import Conflict, NotFound
from ..schemas import WeaponIn

_SELECT = """
SELECT w.id, w.name, w.slug, w.category, w.is_demo,
       (SELECT COUNT(*) FROM profiles p WHERE p.weapon_id = w.id) AS profile_count,
       (SELECT COUNT(*) FROM images i WHERE i.weapon_id = w.id AND i.is_reference = 1)
           AS reference_count,
       (SELECT i.id FROM images i WHERE i.weapon_id = w.id AND i.is_reference = 1
         ORDER BY i.id LIMIT 1) AS cover_image_id
FROM weapons w
"""


def _hydrate(conn: sqlite3.Connection, rows: list[sqlite3.Row]) -> list[dict]:
    operators: dict[int, list[dict]] = {}
    for row in conn.execute(
        "SELECT wo.weapon_id, o.id, o.name FROM weapon_operators wo "
        "JOIN operators o ON o.id = wo.operator_id ORDER BY fold(o.name)"
    ):
        operators.setdefault(row["weapon_id"], []).append({"id": row["id"], "name": row["name"]})
    return [
        {**dict(row), "is_demo": bool(row["is_demo"]), "operators": operators.get(row["id"], [])}
        for row in rows
    ]


def list_all(
    conn: sqlite3.Connection, search: str = "", category: str = "", operator_id: int | None = None
) -> list[dict]:
    where, args = ["1 = 1"], []
    if search.strip():
        # Compara também sem pontuação, para "r4c" encontrar "R4-C".
        where.append(
            "(instr(fold(w.name), ?) OR (? <> '' AND instr(w.slug, ?)) OR EXISTS ("
            "SELECT 1 FROM weapon_operators wo JOIN operators o ON o.id = wo.operator_id "
            "WHERE wo.weapon_id = w.id AND instr(fold(o.name), ?)))"
        )
        term, slug = fold(search.strip()), slugify(search)
        args += [term, slug, slug, term]
    if category:
        where.append("w.category = ?")
        args.append(category)
    if operator_id is not None:
        where.append(
            "EXISTS (SELECT 1 FROM weapon_operators wo WHERE wo.weapon_id = w.id "
            "AND wo.operator_id = ?)"
        )
        args.append(operator_id)
    rows = conn.execute(
        f"{_SELECT} WHERE {' AND '.join(where)} ORDER BY w.is_demo, fold(w.name)", args
    ).fetchall()
    return _hydrate(conn, rows)


def get(conn: sqlite3.Connection, weapon_id: int) -> dict:
    row = conn.execute(f"{_SELECT} WHERE w.id = ?", (weapon_id,)).fetchone()
    if row is None:
        raise NotFound("Arma não encontrada.")
    return _hydrate(conn, [row])[0]


def by_slug(conn: sqlite3.Connection) -> dict[str, dict]:
    return {w["slug"]: w for w in list_all(conn)}


def _set_operators(conn: sqlite3.Connection, weapon_id: int, names: list[str]) -> None:
    conn.execute("DELETE FROM weapon_operators WHERE weapon_id = ?", (weapon_id,))
    conn.executemany(
        "INSERT INTO weapon_operators VALUES (?, ?)",
        [(weapon_id, ensure_operator(conn, name)) for name in names],
    )


def create(conn: sqlite3.Connection, data: WeaponIn, *, demo: bool = False) -> dict:
    try:
        cursor = conn.execute(
            "INSERT INTO weapons (name, slug, category, is_demo, created_at) VALUES (?,?,?,?,?)",
            (data.name, slugify(data.name), data.category, demo, now()),
        )
    except sqlite3.IntegrityError as exc:
        raise Conflict(f"Já existe uma arma chamada {data.name}.") from exc
    _set_operators(conn, cursor.lastrowid, data.operators)
    return get(conn, cursor.lastrowid)


def update(conn: sqlite3.Connection, weapon_id: int, data: WeaponIn) -> dict:
    get(conn, weapon_id)
    try:
        conn.execute(
            "UPDATE weapons SET name = ?, slug = ?, category = ? WHERE id = ?",
            (data.name, slugify(data.name), data.category, weapon_id),
        )
    except sqlite3.IntegrityError as exc:
        raise Conflict(f"Já existe uma arma chamada {data.name}.") from exc
    _set_operators(conn, weapon_id, data.operators)
    return get(conn, weapon_id)


def delete(conn: sqlite3.Connection, weapon_id: int) -> None:
    weapon = get(conn, weapon_id)
    if weapon["profile_count"]:
        raise Conflict(
            f"{weapon['name']} tem {weapon['profile_count']} perfil(is). "
            "Exclua os perfis antes de excluir a arma.",
            profile_count=weapon["profile_count"],
        )
    # Referência sem arma não faz sentido: a imagem volta a ser comum.
    conn.execute("UPDATE images SET is_reference = 0 WHERE weapon_id = ?", (weapon_id,))
    conn.execute("DELETE FROM weapons WHERE id = ?", (weapon_id,))


def list_operators(conn: sqlite3.Connection) -> list[dict]:
    """Operadores em uso por alguma arma ou perfil."""
    return [
        dict(r)
        for r in conn.execute(
            "SELECT id, name FROM operators o WHERE "
            "EXISTS (SELECT 1 FROM weapon_operators WHERE operator_id = o.id) OR "
            "EXISTS (SELECT 1 FROM profiles WHERE operator_id = o.id) ORDER BY fold(name)"
        )
    ]


def list_categories(conn: sqlite3.Connection) -> list[str]:
    return [
        r[0] for r in conn.execute("SELECT DISTINCT category FROM weapons ORDER BY fold(category)")
    ]
