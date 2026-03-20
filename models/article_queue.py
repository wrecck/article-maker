"""Article queue model: titles waiting to be generated into articles."""
import json
from database.connection import get_cursor


def insert(title, website=None, internal_pages=None):
    """Add a title to the queue."""
    pages_json = json.dumps(internal_pages) if isinstance(internal_pages, list) else internal_pages
    with get_cursor() as cur:
        cur.execute(
            """INSERT INTO article_queue (title, website, internal_pages, status)
               VALUES (?, ?, ?, 'queued')""",
            (title.strip(), website.strip() if website else None, pages_json),
        )
        return cur.lastrowid


def insert_batch(titles, website=None, internal_pages=None):
    """Add multiple titles to the queue."""
    pages_json = json.dumps(internal_pages) if isinstance(internal_pages, list) else internal_pages
    ids = []
    with get_cursor() as cur:
        for title in titles:
            if title.strip():
                cur.execute(
                    """INSERT INTO article_queue (title, website, internal_pages, status)
                       VALUES (?, ?, ?, 'queued')""",
                    (title.strip(), website.strip() if website else None, pages_json),
                )
                ids.append(cur.lastrowid)
    return ids


def get_queued(limit=10, include_failed=True):
    """Get queued items ready for processing. By default also includes failed items so they can be retried."""
    with get_cursor() as cur:
        if include_failed:
            cur.execute(
                """SELECT id, title, website, internal_pages, status, created_at
                   FROM article_queue
                   WHERE status IN ('queued', 'failed')
                   ORDER BY status = 'queued' DESC, created_at ASC
                   LIMIT ?""",
                (limit,),
            )
        else:
            cur.execute(
                """SELECT id, title, website, internal_pages, status, created_at
                   FROM article_queue
                   WHERE status = 'queued'
                   ORDER BY created_at ASC
                   LIMIT ?""",
                (limit,),
            )
        rows = cur.fetchall()
    return [
        {
            "id": r[0],
            "title": r[1],
            "website": r[2],
            "internal_pages": json.loads(r[3]) if r[3] else [],
            "status": r[4],
            "created_at": r[5],
        }
        for r in rows
    ]


def mark_processing(queue_id):
    """Mark queue item as processing."""
    with get_cursor() as cur:
        cur.execute(
            "UPDATE article_queue SET status = 'processing', processed_at = datetime('now') WHERE id = ?",
            (queue_id,),
        )


def mark_completed(queue_id):
    """Mark queue item as completed."""
    with get_cursor() as cur:
        cur.execute(
            "UPDATE article_queue SET status = 'completed', processed_at = datetime('now') WHERE id = ?",
            (queue_id,),
        )


def mark_failed(queue_id):
    """Mark queue item as failed."""
    with get_cursor() as cur:
        cur.execute(
            "UPDATE article_queue SET status = 'failed', processed_at = datetime('now') WHERE id = ?",
            (queue_id,),
        )


def list_all(limit=50, offset=0):
    """List all queue items."""
    with get_cursor() as cur:
        cur.execute(
            """SELECT id, title, website, internal_pages, status, created_at, processed_at
               FROM article_queue
               ORDER BY created_at DESC
               LIMIT ? OFFSET ?""",
            (limit, offset),
        )
        rows = cur.fetchall()
    return [
        {
            "id": r[0],
            "title": r[1],
            "website": r[2],
            "internal_pages": json.loads(r[3]) if r[3] else [],
            "status": r[4],
            "created_at": r[5],
            "processed_at": r[6],
        }
        for r in rows
    ]


def count(status=None):
    """Count queue items, optionally filtered by status."""
    with get_cursor() as cur:
        if status:
            cur.execute("SELECT COUNT(*) FROM article_queue WHERE status = ?", (status,))
        else:
            cur.execute("SELECT COUNT(*) FROM article_queue")
        return cur.fetchone()[0]
