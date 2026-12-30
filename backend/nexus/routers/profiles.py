"""Perfis de configuração."""

from fastapi import APIRouter

from ..context import Conn
from ..repositories import profiles
from ..schemas import ProfileIn, ProfilePatch

router = APIRouter(prefix="/api/profiles", tags=["perfis"])


@router.get("")
def list_profiles(
    conn: Conn,
    search: str = "",
    category: str = "",
    operator_id: int | None = None,
    weapon_id: int | None = None,
) -> list[dict]:
    return profiles.list_all(conn, search, category, operator_id, weapon_id)


@router.post("", status_code=201)
def create_profile(data: ProfileIn, conn: Conn) -> dict:
    return profiles.create(conn, data)


@router.get("/{profile_id}")
def get_profile(profile_id: int, conn: Conn) -> dict:
    return profiles.get(conn, profile_id)


@router.patch("/{profile_id}")
def update_profile(profile_id: int, patch: ProfilePatch, conn: Conn) -> dict:
    return profiles.update(conn, profile_id, patch)


@router.post("/{profile_id}/duplicate", status_code=201)
def duplicate_profile(profile_id: int, conn: Conn) -> dict:
    return profiles.duplicate(conn, profile_id)


@router.delete("/{profile_id}", status_code=204)
def delete_profile(profile_id: int, conn: Conn) -> None:
    profiles.delete(conn, profile_id)
