"""Objetos compartilhados pelas rotas."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request

from .config import Paths
from .db import Database
from .services.analyzer import Analyzer
from .services.detector import Detector


@dataclass(frozen=True)
class Context:
    paths: Paths
    db: Database
    detector: Detector
    analyzer: Analyzer


def get_context(request: Request) -> Context:
    return request.app.state.context


Ctx = Annotated[Context, Depends(get_context)]


def get_connection(ctx: Ctx) -> Iterator[sqlite3.Connection]:
    with ctx.db.connect() as conn:
        yield conn


# scope="function": confirma a transação ANTES de enviar a resposta. Sem isso,
# a interface poderia recarregar os dados antes de eles estarem gravados.
Conn = Annotated[sqlite3.Connection, Depends(get_connection, scope="function")]
