"""Sources model: registry of data sources (Google Trends, Reddit, etc.)."""
import json
from database.connection import get_cursor


def get_all():
    with get_cursor() as cur:
        cur.execute(
            "SELECT id, name, enabled, config, created_at FROM sources ORDER BY id"
        )
        rows = cur.fetchall()
    return [
        {
            "id": r[0],
            "name": r[1],
            "enabled": bool(r[2]),
            "config": json.loads(r[3]) if r[3] else {},
            "created_at": r[4],
        }
        for r in rows
    ]


def get_enabled():
    with get_cursor() as cur:
        cur.execute(
            "SELECT id, name, config FROM sources WHERE enabled = 1 ORDER BY id"
        )
        rows = cur.fetchall()
    return [
        {"id": r[0], "name": r[1], "config": json.loads(r[2]) if r[2] else {}}
        for r in rows
    ]


def get_by_id(source_id):
    with get_cursor() as cur:
        cur.execute(
            "SELECT id, name, enabled, config, created_at FROM sources WHERE id = ?",
            (source_id,),
        )
        row = cur.fetchone()
    if row is None:
        return None
    return {
        "id": row[0],
        "name": row[1],
        "enabled": bool(row[2]),
        "config": json.loads(row[3]) if row[3] else {},
        "created_at": row[4],
    }


def get_by_name(name):
    with get_cursor() as cur:
        cur.execute(
            "SELECT id, name, enabled, config FROM sources WHERE name = ?",
            (name,),
        )
        row = cur.fetchone()
    if row is None:
        return None
    return {
        "id": row[0],
        "name": row[1],
        "enabled": bool(row[2]),
        "config": json.loads(row[3]) if row[3] else {},
    }


def upsert(name, enabled=True, config=None):
    config = config or {}
    with get_cursor() as cur:
        cur.execute(
            """INSERT INTO sources (name, enabled, config)
               VALUES (?, ?, ?)
               ON CONFLICT(name) DO UPDATE SET enabled = excluded.enabled, config = excluded.config""",
            (name, 1 if enabled else 0, json.dumps(config)),
        )
        cur.execute("SELECT id FROM sources WHERE name = ?", (name,))
        return cur.fetchone()[0]


def set_enabled(source_id, enabled):
    with get_cursor() as cur:
        cur.execute("UPDATE sources SET enabled = ? WHERE id = ?", (1 if enabled else 0, source_id))


def update_config(source_id, config):
    with get_cursor() as cur:
        cur.execute("UPDATE sources SET config = ? WHERE id = ?", (json.dumps(config), source_id))
