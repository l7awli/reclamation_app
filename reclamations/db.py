import sqlite3
from pathlib import Path

_DB_PATH = None


def _connect() -> sqlite3.Connection:
    con = sqlite3.connect(_DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_schema(path: Path) -> None:
    global _DB_PATH
    _DB_PATH = str(path)
    with _connect() as con:
        con.execute(
            """CREATE TABLE IF NOT EXISTS complaints(
                id INTEGER PRIMARY KEY,
                ref TEXT UNIQUE NOT NULL,
                category TEXT NOT NULL,
                zone TEXT NOT NULL,
                description TEXT NOT NULL,
                contact TEXT,
                photo BLOB,
                photo_type TEXT,
                status TEXT NOT NULL DEFAULT 'Nouvelle'
                    CHECK(status IN ('Nouvelle','En cours','Résolue','Archivée')),
                note TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            )"""
        )
        con.execute("CREATE INDEX IF NOT EXISTS idx_filtres ON complaints(status, category, zone)")
        con.execute("CREATE INDEX IF NOT EXISTS idx_date ON complaints(created_at)")


def query(sql: str, args: tuple = ()):
    con = _connect()
    try:
        return con.execute(sql, args).fetchall()
    finally:
        con.close()


def execute(sql: str, args: tuple = ()) -> int:
    con = _connect()
    try:
        with con:
            cur = con.execute(sql, args)
            return cur.lastrowid
    finally:
        con.close()
