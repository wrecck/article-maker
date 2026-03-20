"""Settings model: key-value store for bot and app config."""
import json
from database.connection import get_cursor


def get(key, default=None):
    with get_cursor() as cur:
        cur.execute("SELECT value FROM settings WHERE key = ?", (key,))
        row = cur.fetchone()
    if row is None:
        return default
    val = row[0]
    try:
        return json.loads(val)
    except (TypeError, json.JSONDecodeError):
        return val


def set(key, value):
    if isinstance(value, (dict, list)):
        value = json.dumps(value)
    elif value is not None:
        value = str(value)
    with get_cursor() as cur:
        cur.execute(
            """INSERT INTO settings (key, value, updated_at)
               VALUES (?, ?, datetime('now'))
               ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = datetime('now')""",
            (key, value),
        )


def get_all():
    with get_cursor() as cur:
        cur.execute("SELECT key, value, updated_at FROM settings ORDER BY key")
        rows = cur.fetchall()
    out = {}
    for r in rows:
        try:
            out[r[0]] = json.loads(r[1])
        except (TypeError, json.JSONDecodeError):
            out[r[0]] = r[1]
    return out
