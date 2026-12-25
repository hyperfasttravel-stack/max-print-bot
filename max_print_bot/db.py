from __future__ import annotations

import sqlite3

from pathlib import Path

from .config import BASE_DIR

def get_db_path(cfg: dict | None = None) -> Path:
    raw = ((cfg or {}).get("storage") or {}).get("db_path")
    if raw:
        p = Path(raw)
        return p if p.is_absolute() else BASE_DIR / p
    return BASE_DIR / "db.sqlite3"

def get_conn(db_path: Path | None = None) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path or get_db_path())
    conn.row_factory = sqlite3.Row
    return conn

def init_db(db_path: Path | None = None) -> None:
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            dedup_key TEXT UNIQUE,
            user_id TEXT,
            file_name TEXT,
            file_path TEXT,
            status TEXT DEFAULT 'pending',
            attempts INTEGER DEFAULT 0,
            last_error TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cur.execute("PRAGMA table_info(jobs)")
    cols = {row[1] for row in cur.fetchall()}
    for col_name, col_def in (
        ("dedup_key", "TEXT UNIQUE"),
        ("attempts", "INTEGER DEFAULT 0"),
        ("last_error", "TEXT"),
    ):
        if col_name not in cols:
            cur.execute(f"ALTER TABLE jobs ADD COLUMN {col_name} {col_def}")
    conn.commit()
    conn.close()

def cleanup_old_jobs(db_path: Path | None = None, days: int = 7) -> int:
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute(
        "DELETE FROM jobs WHERE status IN ('printed', 'notified') AND updated_at < datetime('now', ?)",
        (f"-{int(days)} days",),
    )
    deleted = cur.rowcount
    conn.commit()
    conn.close()
    return deleted
