"""Perfis de configuração."""

from __future__ import annotations

import sqlite3

from ..db import fold, now, slugify
from ..errors import NexusError, NotFound
from ..schemas import ProfileIn, ProfilePatch

_SELECT = """
SELECT p.id, p.label, p.weapon_id, w.name AS weapon_name, w.category, w.is_demo,
       p.operator_id, o.name AS operator_name, p.x, p.y, p.notes, p.created_at, p.updated_at
FROM profiles p
JOIN weapons w ON w.id = p.weapon_id
LEFT JOIN operators o ON o.id = p.operator_id
"""


def _row(row: sqlite3.Row) -> dict:
    return {**dict(row), "is_demo": bool(row["is_demo"])}


def list_all(
    conn: sqlite3.Connection,
    search: str = "",
    category: str = "",
    operator_id: int | None = None,
    weapon_id: int | None = None,
    limit: int | None = None,
) -> list[dict]:
    where, args = ["1 = 1"], []
    if search.strip():
        where.append(
            "(instr(fold(w.name || ' ' || COALESCE(o.name, '') || ' ' || p.label || ' ' "
            "|| p.notes), ?) OR (? <> '' AND instr(w.slug, ?)))"
        )
        slug = slugify(search)
        args += [fold(search.strip()), slug, slug]
    for column, value in (
        ("w.category", category or None),
        ("p.operator_id", operator_id),
        ("p.weapon_id", weapon_id),
    ):
        if value is not None:
            where.append(f"{column} = ?")
            args.append(value)
    sql = f"{_SELECT} WHERE {' AND '.join(where)} ORDER BY p.updated_at DESC, p.id DESC"
    if limit is not None:
        sql += " LIMIT ?"
        args.append(limit)
    return [_row(r) for r in conn.execute(sql, args)]


def get(conn: sqlite3.Connection, profile_id: int) -> dict:
    row = conn.execute(f"{_SELECT} WHERE p.id = ?", (profile_id,)).fetchone()
    if row is None:
        raise NotFound("Perfil não encontrado.")
    return _row(row)


def _check_links(conn: sqlite3.Connection, weapon_id: int, operator_id: int | None) -> None:
    if not conn.execute("SELECT 1 FROM weapons WHERE id = ?", (weapon_id,)).fetchone():
        raise NotFound("Arma não encontrada.")
    if operator_id is not None and not conn.execute(
        "SELECT 1 FROM weapon_operators WHERE weapon_id = ? AND operator_id = ?",
        (weapon_id, operator_id),
    ).fetchone():
        raise NexusError("Esse operador não usa a arma escolhida.", field="operator_id")


def create(conn: sqlite3.Connection, data: ProfileIn) -> dict:
    _check_links(conn, data.weapon_id, data.operator_id)
    stamp = now()
    cursor = conn.execute(
        "INSERT INTO profiles (label, weapon_id, operator_id, x, y, notes, created_at, updated_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (data.label, data.weapon_id, data.operator_id, data.x, data.y, data.notes, stamp, stamp),
    )
    return get(conn, cursor.lastrowid)


def update(conn: sqlite3.Connection, profile_id: int, patch: ProfilePatch) -> dict:
    current = get(conn, profile_id)
    # Só grava o que mudou de fato, para não mexer na data à toa.
    changes = {
        k: v for k, v in patch.model_dump(exclude_unset=True).items() if current[k] != v
    }
    if not changes:
        return current
    if changes.keys() & {"weapon_id", "operator_id"}:
        merged = {**current, **changes}
        _check_links(conn, merged["weapon_id"], merged["operator_id"])
    # Os nomes das colunas vêm dos campos de ProfilePatch, nunca do usuário.
    assignments = ", ".join(f"{column} = ?" for column in changes)
    conn.execute(
        f"UPDATE profiles SET {assignments}, updated_at = ? WHERE id = ?",
        (*changes.values(), now(), profile_id),
    )
    return get(conn, profile_id)


def duplicate(conn: sqlite3.Connection, profile_id: int) -> dict:
    source = get(conn, profile_id)
    suffix = " (cópia)"
    label = (source["label"] or "Perfil")[: 60 - len(suffix)] + suffix
    return create(
        conn,
        ProfileIn(
            weapon_id=source["weapon_id"],
            # Um vínculo removido da arma não pode impedir a cópia.
            operator_id=source["operator_id"]
            if conn.execute(
                "SELECT 1 FROM weapon_operators WHERE weapon_id = ? AND operator_id = ?",
                (source["weapon_id"], source["operator_id"]),
            ).fetchone()
            else None,
            label=label,
            x=source["x"],
            y=source["y"],
            notes=source["notes"],
        ),
    )


def delete(conn: sqlite3.Connection, profile_id: int) -> None:
    if not conn.execute("DELETE FROM profiles WHERE id = ?", (profile_id,)).rowcount:
        raise NotFound("Perfil não encontrado.")


def count(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) FROM profiles").fetchone()[0]
