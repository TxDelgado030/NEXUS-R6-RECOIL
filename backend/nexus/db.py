"""Conexão SQLite, esquema e carga inicial da biblioteca."""

from __future__ import annotations

import json
import re
import sqlite3
import unicodedata
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

SEED_FILE = Path(__file__).parent / "data" / "weapons.json"

# AUTOINCREMENT: um id excluído nunca volta a ser usado por outro registro.
SCHEMA = """
CREATE TABLE operators (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    slug TEXT NOT NULL UNIQUE
);
CREATE TABLE weapons (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL,
    slug       TEXT NOT NULL UNIQUE,
    category   TEXT NOT NULL,
    is_demo    INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE TABLE weapon_operators (
    weapon_id   INTEGER NOT NULL REFERENCES weapons(id) ON DELETE CASCADE,
    operator_id INTEGER NOT NULL REFERENCES operators(id),
    PRIMARY KEY (weapon_id, operator_id)
) WITHOUT ROWID;
CREATE TABLE profiles (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    label       TEXT NOT NULL DEFAULT '',
    weapon_id   INTEGER NOT NULL REFERENCES weapons(id) ON DELETE RESTRICT,
    operator_id INTEGER REFERENCES operators(id),
    x           REAL NOT NULL DEFAULT 0,
    y           REAL NOT NULL DEFAULT 0,
    notes       TEXT NOT NULL DEFAULT '',
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);
CREATE INDEX idx_profiles_weapon ON profiles(weapon_id, updated_at DESC);
CREATE INDEX idx_profiles_updated ON profiles(updated_at DESC);
CREATE TABLE images (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    file         TEXT NOT NULL UNIQUE,
    name         TEXT NOT NULL,
    width        INTEGER NOT NULL,
    height       INTEGER NOT NULL,
    is_reference INTEGER NOT NULL DEFAULT 0,
    weapon_id    INTEGER REFERENCES weapons(id) ON DELETE SET NULL,
    is_demo      INTEGER NOT NULL DEFAULT 0,
    created_at   TEXT NOT NULL
);
CREATE TABLE settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
) WITHOUT ROWID;
"""
SCHEMA_VERSION = 1


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def fold(text: str) -> str:
    """Minúsculas e sem acentos: 'Nøkk' -> 'nokk', 'Capitão' -> 'capitao'."""
    text = text.replace("ø", "o").replace("Ø", "O")
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).casefold()


def slugify(text: str) -> str:
    """Chave de comparação que ignora caixa, acentos, espaços e pontuação."""
    return re.sub(r"[^a-z0-9]+", "", fold(text))


class Database:
    def __init__(self, path: Path) -> None:
        self.path = path

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        """Abre uma transação: confirma ao sair e desfaz se houver erro."""
        conn = sqlite3.connect(self.path, timeout=10, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.create_function("fold", 1, fold, deterministic=True)
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def initialize(self) -> None:
        with self.connect() as conn:
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            if version > SCHEMA_VERSION:
                raise RuntimeError(
                    f"O banco {self.path} foi criado por uma versão mais nova do NEXUS R6."
                )
            if version == SCHEMA_VERSION:
                return
            conn.execute("PRAGMA journal_mode = WAL")
            # Sem executescript: ele confirma a transação antes da hora.
            conn.execute("BEGIN")
            for statement in SCHEMA.split(";"):
                if statement.strip():
                    conn.execute(statement)
            seed_library(conn)
            conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")

    def backup(self, target: Path) -> None:
        source = sqlite3.connect(self.path)
        copy = sqlite3.connect(target)
        try:
            source.backup(copy)
        finally:
            copy.close()
            source.close()


def load_seed() -> dict:
    return json.loads(SEED_FILE.read_text(encoding="utf-8"))


def ensure_operator(conn: sqlite3.Connection, name: str) -> int:
    slug = slugify(name)
    conn.execute(
        "INSERT INTO operators (name, slug) VALUES (?, ?) ON CONFLICT(slug) DO NOTHING",
        (name, slug),
    )
    return conn.execute("SELECT id FROM operators WHERE slug = ?", (slug,)).fetchone()[0]


def seed_library(conn: sqlite3.Connection) -> int:
    """Insere as armas de fábrica que faltam; nunca altera as existentes."""
    added = 0
    for item in load_seed()["weapons"]:
        cursor = conn.execute(
            "INSERT INTO weapons (name, slug, category, created_at) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(slug) DO NOTHING",
            (item["name"], slugify(item["name"]), item["category"], now()),
        )
        if not cursor.rowcount:
            continue
        added += 1
        conn.executemany(
            "INSERT INTO weapon_operators VALUES (?, ?)",
            [(cursor.lastrowid, ensure_operator(conn, op)) for op in item["operators"]],
        )
    return added
