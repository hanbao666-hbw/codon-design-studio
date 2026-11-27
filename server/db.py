"""SQLite 持久化：设计历史。"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS designs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at  TEXT    NOT NULL,
    host        TEXT    NOT NULL,
    protein     TEXT    NOT NULL,
    nt          TEXT    NOT NULL,
    cai         REAL    NOT NULL,
    gc          REAL    NOT NULL,
    feasible    INTEGER NOT NULL,
    params      TEXT    NOT NULL
);
"""


@contextmanager
def connect(db_path: str | Path) -> Iterator[sqlite3.Connection]:
    connection = sqlite3.connect(str(db_path))
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    finally:
        connection.close()


def init_db(db_path: str | Path) -> None:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    with connect(db_path) as connection:
        connection.executescript(SCHEMA)


def save_design(
    db_path: str | Path,
    host: str,
    protein: str,
    nt: str,
    cai_value: float,
    gc: float,
    feasible: bool,
    params: dict,
) -> int:
    with connect(db_path) as connection:
        cursor = connection.execute(
            "INSERT INTO designs (created_at, host, protein, nt, cai, gc, feasible, params)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                datetime.now().isoformat(timespec="seconds"),
                host,
                protein,
                nt,
                cai_value,
                gc,
                int(feasible),
                json.dumps(params, ensure_ascii=False),
            ),
        )
        return int(cursor.lastrowid)


def list_designs(db_path: str | Path, limit: int = 20) -> list[dict]:
    with connect(db_path) as connection:
        rows = connection.execute(
            "SELECT id, created_at, host, cai, gc, feasible, protein, nt"
            " FROM designs ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [
        {
            "id": row["id"],
            "created_at": row["created_at"],
            "host": row["host"],
            "cai": round(row["cai"], 4),
            "gc": round(row["gc"], 4),
            "feasible": bool(row["feasible"]),
            "protein_length": len(row["protein"]),
            "nt_length": len(row["nt"]),
            "nt_preview": row["nt"][:60],
        }
        for row in rows
    ]


def get_design(db_path: str | Path, design_id: int) -> dict | None:
    with connect(db_path) as connection:
        row = connection.execute("SELECT * FROM designs WHERE id = ?", (design_id,)).fetchone()
    if row is None:
        return None
    return {
        "id": row["id"],
        "created_at": row["created_at"],
        "host": row["host"],
        "protein": row["protein"],
        "nt": row["nt"],
        "cai": round(row["cai"], 4),
        "gc": round(row["gc"], 4),
        "feasible": bool(row["feasible"]),
        "params": json.loads(row["params"]),
    }
