"""Topics model: discovered topics from sources."""
import json
from database.connection import get_cursor


def insert(source_id, title, description=None, url=None, score=None, external_id=None, metadata=None):
    with get_cursor() as cur:
        cur.execute(
            """INSERT INTO topics (source_id, external_id, title, description, url, score, metadata, collected_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))""",
            (
                source_id,
                external_id,
                title,
                description,
                url,
                score,
                json.dumps(metadata) if metadata else None,
            ),
        )
        return cur.lastrowid


def upsert_by_source_external(source_id, external_id, title, description=None, url=None, score=None, metadata=None):
    """Insert or replace to avoid duplicates by (source_id, external_id)."""
    with get_cursor() as cur:
        cur.execute(
            """INSERT INTO topics (source_id, external_id, title, description, url, score, metadata, collected_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))
               ON CONFLICT(source_id, external_id) WHERE external_id IS NOT NULL
               DO UPDATE SET title=excluded.title, description=excluded.description, url=excluded.url,
                 score=excluded.score, metadata=excluded.metadata, collected_at=datetime('now')""",
            (
                source_id,
                external_id,
                title,
                description,
                url,
                score,
                json.dumps(metadata) if metadata else None,
            ),
        )
        return cur.lastrowid


def list_paginated(limit=50, offset=0, source_id=None, order_by="created_at", order_desc=True):
    order_col = "created_at" if order_by == "created_at" else "score"
    direction = "DESC" if order_desc else "ASC"
    with get_cursor() as cur:
        if source_id is not None:
            cur.execute(
                f"""SELECT t.id, t.source_id, s.name as source_name, t.external_id, t.title, t.description, t.url, t.score, t.metadata, t.created_at, t.collected_at
                    FROM topics t JOIN sources s ON t.source_id = s.id
                    WHERE t.source_id = ?
                    ORDER BY t.{order_col} {direction}
                    LIMIT ? OFFSET ?""",
                (source_id, limit, offset),
            )
        else:
            cur.execute(
                f"""SELECT t.id, t.source_id, s.name as source_name, t.external_id, t.title, t.description, t.url, t.score, t.metadata, t.created_at, t.collected_at
                    FROM topics t JOIN sources s ON t.source_id = s.id
                    ORDER BY t.{order_col} {direction}
                    LIMIT ? OFFSET ?""",
                (limit, offset),
            )
        rows = cur.fetchall()
    return [
        {
            "id": r[0],
            "source_id": r[1],
            "source_name": r[2],
            "external_id": r[3],
            "title": r[4],
            "description": r[5],
            "url": r[6],
            "score": r[7],
            "metadata": json.loads(r[8]) if r[8] else None,
            "created_at": r[9],
            "collected_at": r[10],
        }
        for r in rows
    ]


def count(source_id=None):
    with get_cursor() as cur:
        if source_id is not None:
            cur.execute("SELECT COUNT(*) FROM topics WHERE source_id = ?", (source_id,))
        else:
            cur.execute("SELECT COUNT(*) FROM topics")
        return cur.fetchone()[0]


def get_without_articles(limit=50):
    """Topics that do not yet have an associated article."""
    with get_cursor() as cur:
        cur.execute(
            """SELECT t.id, t.source_id, t.title, t.description, t.url, t.score, t.metadata, s.name as source_name
               FROM topics t
               JOIN sources s ON t.source_id = s.id
               WHERE NOT EXISTS (SELECT 1 FROM articles a WHERE a.topic_id = t.id)
               ORDER BY t.created_at DESC
               LIMIT ?""",
            (limit,),
        )
        rows = cur.fetchall()
    return [
        {
            "id": r[0],
            "source_id": r[1],
            "title": r[2],
            "description": r[3],
            "url": r[4],
            "score": r[5],
            "metadata": json.loads(r[6]) if r[6] else None,
            "source_name": r[7],
        }
        for r in rows
    ]


def get_by_id(topic_id):
    with get_cursor() as cur:
        cur.execute(
            """SELECT t.id, t.source_id, t.external_id, t.title, t.description, t.url, t.score, t.metadata, t.created_at
               FROM topics t WHERE t.id = ?""",
            (topic_id,),
        )
        row = cur.fetchone()
    if row is None:
        return None
    return {
        "id": row[0],
        "source_id": row[1],
        "external_id": row[2],
        "title": row[3],
        "description": row[4],
        "url": row[5],
        "score": row[6],
        "metadata": json.loads(row[7]) if row[7] else None,
        "created_at": row[8],
    }
