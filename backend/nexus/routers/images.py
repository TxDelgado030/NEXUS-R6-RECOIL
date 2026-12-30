"""Imagens, análise, demonstração e modelo YOLO."""

import uuid
from pathlib import PurePath

from fastapi import APIRouter, UploadFile
from fastapi.responses import FileResponse

from .. import config
from ..context import Conn, Ctx
from ..db import slugify
from ..errors import InvalidModel, NotFound, TooLarge
from ..repositories import images, weapons
from ..schemas import AnalyzeIn, CropIn, ReferenceIn
from ..services import demo, image_store

router = APIRouter(prefix="/api", tags=["analisador"])


@router.get("/images")
def list_images(conn: Conn, reference: bool | None = None) -> list[dict]:
    return images.list_all(conn, reference)


@router.post("/images", status_code=201)
def import_image(file: UploadFile, ctx: Ctx, conn: Conn) -> dict:
    data = file.file.read(config.MAX_IMAGE_BYTES + 1)
    stored, width, height = image_store.save(ctx.paths.images, data)
    try:
        # Alguns navegadores mandam o caminho inteiro; interessa só o nome.
        name = PurePath((file.filename or "imagem").replace("\\", "/")).name[:120]
        return images.add(conn, file=stored, name=name, width=width, height=height)
    except Exception:
        image_store.remove(ctx.paths.images, stored)
        raise


@router.get("/images/{image_id}/file")
def image_file(image_id: int, ctx: Ctx, conn: Conn) -> FileResponse:
    path = ctx.paths.images / images.get(conn, image_id)["file"]
    if not path.exists():
        raise NotFound("O arquivo desta imagem não está mais no disco.")
    return FileResponse(path, headers={"X-Content-Type-Options": "nosniff"})


@router.put("/images/{image_id}/reference")
def set_reference(image_id: int, data: ReferenceIn, conn: Conn) -> dict:
    return images.set_reference(conn, image_id, data.weapon_id)


@router.post("/images/{image_id}/crop", status_code=201)
def crop_image(image_id: int, data: CropIn, ctx: Ctx, conn: Conn) -> dict:
    """Cria uma nova imagem com o trecho escolhido; a original não muda."""
    source = images.get(conn, image_id)
    stored, width, height = image_store.crop(
        ctx.paths.images, source["file"], data.x, data.y, data.width, data.height
    )
    try:
        stem = PurePath(source["name"]).stem[:100]
        return images.add(
            conn, file=stored, name=f"{stem} (recorte).png", width=width, height=height,
            demo=source["is_demo"],
        )
    except Exception:
        image_store.remove(ctx.paths.images, stored)
        raise


@router.delete("/images/{image_id}", status_code=204)
def delete_image(image_id: int, ctx: Ctx) -> None:
    with ctx.db.connect() as conn:
        image = images.delete(conn, image_id)
    image_store.remove(ctx.paths.images, image["file"])


@router.post("/analyze")
def analyze(data: AnalyzeIn, ctx: Ctx, conn: Conn) -> dict:
    return ctx.analyzer.analyze(conn, data.image_id)


@router.post("/demo")
def install_demo(ctx: Ctx, conn: Conn) -> dict:
    demo.install(conn, ctx.paths.images)
    return {"installed": True}


@router.delete("/demo", status_code=204)
def remove_demo(ctx: Ctx) -> None:
    with ctx.db.connect() as conn:
        files = demo.remove(conn)
    for file in files:
        image_store.remove(ctx.paths.images, file)


def model_info(ctx: Ctx, conn: Conn) -> dict:
    status = ctx.detector.status
    known = weapons.by_slug(conn)
    unknown = [name for name in status["classes"] if slugify(name) not in known]
    return {**status, "unknown_classes": unknown}


@router.get("/model")
def get_model(ctx: Ctx, conn: Conn) -> dict:
    return model_info(ctx, conn)


@router.post("/model")
def install_model(file: UploadFile, ctx: Ctx, conn: Conn) -> dict:
    if not (file.filename or "").lower().endswith(".onnx"):
        raise InvalidModel("Envie um arquivo .onnx. Modelos .pt precisam ser exportados antes.")
    temporary = ctx.paths.model.with_name(f"{uuid.uuid4().hex}.tmp")
    try:
        written = 0
        with temporary.open("wb") as target:
            while chunk := file.file.read(1024 * 1024):
                written += len(chunk)
                if written > config.MAX_MODEL_BYTES:
                    raise TooLarge(f"O modelo passa de {config.MAX_MODEL_BYTES // 2**20} MB.")
                target.write(chunk)
        ctx.detector.install(temporary)
    finally:
        temporary.unlink(missing_ok=True)
    return model_info(ctx, conn)


@router.delete("/model")
def remove_model(ctx: Ctx, conn: Conn) -> dict:
    ctx.detector.remove()
    return model_info(ctx, conn)
