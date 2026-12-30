"""Erros de domínio, convertidos em respostas HTTP com mensagem em português."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class NexusError(Exception):
    status = 400
    code = "invalid"

    def __init__(self, message: str, **details: object) -> None:
        super().__init__(message)
        self.message = message
        self.details = details


class NotFound(NexusError):
    status, code = 404, "not_found"


class Conflict(NexusError):
    status, code = 409, "conflict"


class InvalidImage(NexusError):
    status, code = 422, "invalid_image"


class InvalidModel(NexusError):
    status, code = 422, "invalid_model"


class TooLarge(NexusError):
    status, code = 413, "too_large"


_MESSAGES = {
    "missing": "Campo obrigatório.",
    "finite_number": "Informe um número finito.",
    "float_type": "Informe um número.",
    "float_parsing": "Informe um número.",
    "int_type": "Informe um número inteiro.",
    "int_parsing": "Informe um número inteiro.",
    "extra_forbidden": "Campo desconhecido.",
    "json_invalid": "JSON inválido.",
}


def _translate(error: dict) -> str:
    kind, ctx = error["type"], error.get("ctx", {})
    if kind in _MESSAGES:
        return _MESSAGES[kind]
    if kind == "string_too_short":
        return "Não pode ficar vazio."
    if kind == "string_too_long":
        return f"Use no máximo {ctx.get('max_length')} caracteres."
    if kind == "greater_than_equal":
        return f"O valor mínimo é {ctx.get('ge'):g}."
    if kind == "less_than_equal":
        return f"O valor máximo é {ctx.get('le'):g}."
    if kind == "value_error":
        return str(ctx.get("error", "Valor inválido."))
    return "Valor inválido."


def install_handlers(app: FastAPI) -> None:
    @app.exception_handler(NexusError)
    async def _domain(_: Request, exc: NexusError) -> JSONResponse:
        return JSONResponse(
            {"error": {"code": exc.code, "message": exc.message, "details": exc.details}},
            status_code=exc.status,
        )

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        fields = {
            ".".join(str(p) for p in e["loc"][1:]) or "body": _translate(e) for e in exc.errors()
        }
        return JSONResponse(
            {
                "error": {
                    "code": "validation",
                    "message": "Confira os campos destacados.",
                    "details": {"fields": fields},
                }
            },
            status_code=422,
        )
