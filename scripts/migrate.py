"""Run database migrations: create schema and apply any ALTERs."""
import os
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database.connection import DEFAULT_DB_PATH, get_connection

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "database" / "schema.sql"


def migrate():
    os.makedirs(os.path.dirname(DEFAULT_DB_PATH), exist_ok=True)
    with open(SCHEMA_PATH, "r") as f:
        sql = f.read()
    conn = get_connection()
    try:
        conn.executescript(sql)
        print("Migration complete. Database at:", DEFAULT_DB_PATH)
    finally:
        conn.close()


if __name__ == "__main__":
    migrate()
