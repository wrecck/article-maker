"""Reset database: drop all tables and recreate from schema. Run scripts/seed.py after to restore defaults."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database.connection import DEFAULT_DB_PATH, get_connection

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "database" / "schema.sql"

# Drop in reverse dependency order (articles -> topics -> users, sources, settings)
DROP_ORDER = ["articles", "topics", "users", "sources", "settings"]


def reset():
    conn = get_connection()
    try:
        cur = conn.cursor()
        for table in DROP_ORDER:
            cur.execute(f"DROP TABLE IF EXISTS {table}")
        conn.commit()
        # Recreate from schema
        with open(SCHEMA_PATH, "r") as f:
            conn.executescript(f.read())
        print("Database reset. Tables recreated at:", DEFAULT_DB_PATH)
        print("Run: python scripts/seed.py  to restore default settings and admin user.")
    finally:
        conn.close()


if __name__ == "__main__":
    reset()
