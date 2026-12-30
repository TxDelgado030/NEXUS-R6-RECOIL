"""Dashboard, status dos módulos, configurações e backup."""

import sqlite3
from datetime import datetime

from .. import __version__, config  # noqa: F401  (config antes do cv2)
import cv2
from fastapi import APIRouter

from ..context import Conn, Ctx
from ..db import load_seed
from ..repositories import images, profiles, settings
from ..schemas import SelectionIn, SettingsPatch
from ..services import demo
from .images import model_info

router = APIRouter(prefix="/api", tags=["sistema"])


def _database_status(ctx: Ctx) -> dict:
    try:
        with ctx.db.connect() as conn:
            result = conn.execute("PRAGMA quick_check(1)").fetchone()[0]
            count = profiles.count(conn)
            library = conn.execute("SELECT COUNT(*) FROM weapons").fetchone()[0]
        healthy = result == "ok"
        return {
            "state": "ready" if healthy else "error",
            "message": "Banco íntegro." if healthy else f"Problema no banco: {result}",
            "path": str(ctx.db.path),
            "size_bytes": ctx.db.path.stat().st_size,
            "profiles": count,
            "weapons": library,
        }
    except (sqlite3.Error, OSError) as exc:
        return {
            "state": "error",
            "message": f"Não foi possível abrir o banco: {exc}",
            "path": str(ctx.db.path),
            "size_bytes": 0,
            "profiles": 0,
            "weapons": 0,
        }


@router.get("/status")
def status(ctx: Ctx) -> dict:
    """Estado de cada módulo, verificado na hora. Responde mesmo com o banco ruim."""
    database = _database_status(ctx)
    references, demo_installed, model = 0, False, ctx.detector.status
    if database["state"] == "ready":
        with ctx.db.connect() as conn:
            references = len(images.list_all(conn, reference=True))
            demo_installed = demo.is_installed(conn)
            model = model_info(ctx, conn)
    return {
        "version": __version__,
        "game_version": load_seed()["game_version"],
        "database": database,
        "analyzer": {
            "opencv_version": cv2.__version__,
            "reference_count": references,
            "comparison_state": "ready" if references else "pending",
            "yolo": model,
            "demo_installed": demo_installed,
        },
    }


@router.get("/dashboard")
def dashboard(conn: Conn) -> dict:
    return {
        "profile_count": profiles.count(conn),
        "weapon_count": conn.execute("SELECT COUNT(*) FROM weapons").fetchone()[0],
        "configured_weapons": conn.execute(
            "SELECT COUNT(DISTINCT weapon_id) FROM profiles"
        ).fetchone()[0],
        "recent_profiles": profiles.list_all(conn, limit=6),
        "selection": settings.get_selection(conn),
    }


@router.get("/selection")
def get_selection(conn: Conn) -> dict:
    return settings.get_selection(conn)


@router.put("/selection")
def set_selection(data: SelectionIn, conn: Conn) -> dict:
    return settings.set_selection(conn, data)


@router.get("/settings")
def get_settings(conn: Conn) -> dict:
    return settings.get_all(conn)


@router.patch("/settings")
def update_settings(patch: SettingsPatch, conn: Conn) -> dict:
    return settings.update(conn, patch)


@router.delete("/settings")
def reset_settings(conn: Conn) -> dict:
    return settings.reset(conn)


@router.post("/backup", status_code=201)
def create_backup(ctx: Ctx) -> dict:
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S-%f")[:-3]
    target = ctx.paths.backups / f"nexus_{stamp}.db"
    ctx.db.backup(target)
    return {"path": str(target), "size_bytes": target.stat().st_size}
