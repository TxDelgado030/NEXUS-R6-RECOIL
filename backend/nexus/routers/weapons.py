"""Biblioteca de armas."""

from fastapi import APIRouter

from ..context import Conn
from ..db import seed_library
from ..repositories import weapons
from ..schemas import WeaponIn

router = APIRouter(prefix="/api", tags=["armas"])


@router.get("/weapons")
def list_weapons(
    conn: Conn, search: str = "", category: str = "", operator_id: int | None = None
) -> list[dict]:
    return weapons.list_all(conn, search, category, operator_id)


@router.post("/weapons", status_code=201)
def create_weapon(data: WeaponIn, conn: Conn) -> dict:
    return weapons.create(conn, data)


@router.post("/weapons/restore")
def restore_library(conn: Conn) -> dict:
    """Recoloca as armas de fábrica que foram excluídas."""
    return {"added": seed_library(conn)}


@router.get("/weapons/{weapon_id}")
def get_weapon(weapon_id: int, conn: Conn) -> dict:
    return weapons.get(conn, weapon_id)


@router.put("/weapons/{weapon_id}")
def update_weapon(weapon_id: int, data: WeaponIn, conn: Conn) -> dict:
    return weapons.update(conn, weapon_id, data)


@router.delete("/weapons/{weapon_id}", status_code=204)
def delete_weapon(weapon_id: int, conn: Conn) -> None:
    weapons.delete(conn, weapon_id)


@router.get("/operators")
def list_operators(conn: Conn) -> list[dict]:
    return weapons.list_operators(conn)


@router.get("/categories")
def list_categories(conn: Conn) -> list[str]:
    return weapons.list_categories(conn)
