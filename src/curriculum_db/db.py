from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Iterable

from .paths import DEFAULT_DB_PATH
from .schema import SCHEMA_SQL


def connect(db_path: Path | str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA_SQL)
    conn.commit()


def upsert_one(
    conn: sqlite3.Connection,
    sql: str,
    params: Iterable[Any],
    lookup_sql: str,
    lookup_params: Iterable[Any],
) -> int:
    conn.execute(sql, tuple(params))
    row = conn.execute(lookup_sql, tuple(lookup_params)).fetchone()
    if row is None:
        raise RuntimeError(f"upsert lookup failed: {lookup_sql}")
    return int(row[0])

