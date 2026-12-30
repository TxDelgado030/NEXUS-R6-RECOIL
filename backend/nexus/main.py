"""Monta a aplicação FastAPI."""

from __future__ import annotations

from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from . import __version__
from .config import load_paths
from .context import Context
from .db import Database
from .errors import install_handlers
from .routers import images, profiles, system, weapons
from .services.analyzer import Analyzer
from .services.detector import Detector

LOCAL_HOSTS = {"127.0.0.1", "localhost", "testserver"}


def create_app(data_dir: Path | None = None) -> FastAPI:
    paths = load_paths(data_dir).ensure()
    database = Database(paths.database)
    database.initialize()
    detector = Detector(paths.model)

    app = FastAPI(title="NEXUS R6", version=__version__)
    app.state.context = Context(
        paths=paths,
        db=database,
        detector=detector,
        analyzer=Analyzer(paths.images, detector),
    )
    install_handlers(app)

    @app.middleware("http")
    async def _local_only(request: Request, call_next):
        """Impede que um site aberto no navegador converse com a API local."""
        origin = request.headers.get("origin")
        if request.url.hostname not in LOCAL_HOSTS or (
            origin and urlsplit(origin).hostname not in LOCAL_HOSTS
        ):
            return JSONResponse(
                {"error": {"code": "forbidden", "message": "Acesso apenas local.", "details": {}}},
                status_code=403,
            )
        return await call_next(request)

    for module in (weapons, profiles, images, system):
        app.include_router(module.router)

    @app.get("/api/{path:path}", include_in_schema=False)
    def _unknown(path: str) -> JSONResponse:
        return JSONResponse(
            {"error": {"code": "not_found", "message": "Endpoint não encontrado.", "details": {}}},
            status_code=404,
        )

    if paths.frontend.is_dir():
        app.mount("/", StaticFiles(directory=paths.frontend, html=True), name="frontend")
    else:

        @app.get("/", include_in_schema=False)
        def _missing() -> JSONResponse:
            return JSONResponse(
                {"error": "Interface não compilada. Rode npm run build na pasta frontend."},
                status_code=503,
            )

    return app
