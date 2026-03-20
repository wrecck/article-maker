"""Database connection helper for SQLite."""
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

# Default DB path: project root / instance / article_maker.db
DEFAULT_DB_PATH = os.environ.get(
    "DATABASE_URI",
    str(Path(__file__).resolve().parent.parent / "instance" / "article_maker.db"),
)


def get_connection(db_path=None):
    """Return a new sqlite3 connection. Caller must close it."""
    path = db_path or DEFAULT_DB_PATH
    os.makedirs(os.path.dirname(path), exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def get_cursor(db_path=None):
    """Context manager: yields a cursor and commits on success."""
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
