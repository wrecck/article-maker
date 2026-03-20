"""Articles model: generated articles from topics."""
import json
import re
from database.connection import get_cursor


def slugify(text):
    s = re.sub(r"[^\w\s-]", "", text).strip().lower()
    return re.sub(r"[-\s]+", "-", s)[:200] or "article"


def insert(topic_id=None, queue_id=None, title=None, body=None, status="draft", slug=None, 
           website=None, internal_pages=None, image_url=None, publish_date=None, metadata=None):
    if not title:
        raise ValueError("title is required")
    slug = slug or slugify(title)
    pages_json = json.dumps(internal_pages) if isinstance(internal_pages, list) else internal_pages
    with get_cursor() as cur:
        cur.execute(
            """INSERT INTO articles (topic_id, queue_id, title, slug, body, status, website, 
               internal_pages, image_url, publish_date, metadata, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))""",
            (
                topic_id,
                queue_id,
                title,
                slug,
                body,
                status,
                website,
                pages_json,
                image_url,
                publish_date,
                json.dumps(metadata) if metadata else None,
            ),
        )
        return cur.lastrowid


def get_by_id(article_id):
    with get_cursor() as cur:
        cur.execute(
            """SELECT id, topic_id, queue_id, title, slug, body, status, website, internal_pages, 
               image_url, publish_date, metadata, created_at, updated_at 
               FROM articles WHERE id = ?""",
            (article_id,),
        )
        row = cur.fetchone()
    if row is None:
        return None
    return _row_to_dict(row)


def get_by_slug(slug):
    with get_cursor() as cur:
        cur.execute(
            """SELECT id, topic_id, queue_id, title, slug, body, status, website, internal_pages, 
               image_url, publish_date, metadata, created_at, updated_at 
               FROM articles WHERE slug = ?""",
            (slug,),
        )
        row = cur.fetchone()
    if row is None:
        return None
    return _row_to_dict(row)


def get_by_id_or_slug(id_or_slug):
    if isinstance(id_or_slug, int) or (isinstance(id_or_slug, str) and id_or_slug.isdigit()):
        return get_by_id(int(id_or_slug))
    return get_by_slug(id_or_slug)


def list_paginated(limit=20, offset=0, topic_id=None, status=None, since=None):
    """List articles. If status is None, returns all statuses."""
    with get_cursor() as cur:
        if topic_id is not None:
            if status:
                if since:
                    cur.execute(
                        """SELECT id, topic_id, queue_id, title, slug, body, status, website, internal_pages, 
                           image_url, publish_date, metadata, created_at, updated_at
                           FROM articles WHERE topic_id = ? AND status = ? AND created_at >= ?
                           ORDER BY created_at DESC LIMIT ? OFFSET ?""",
                        (topic_id, status, since, limit, offset),
                    )
                else:
                    cur.execute(
                        """SELECT id, topic_id, queue_id, title, slug, body, status, website, internal_pages, 
                           image_url, publish_date, metadata, created_at, updated_at
                           FROM articles WHERE topic_id = ? AND status = ?
                           ORDER BY created_at DESC LIMIT ? OFFSET ?""",
                        (topic_id, status, limit, offset),
                    )
            else:
                cur.execute(
                    """SELECT id, topic_id, queue_id, title, slug, body, status, website, internal_pages, 
                       image_url, publish_date, metadata, created_at, updated_at
                       FROM articles WHERE topic_id = ?
                       ORDER BY created_at DESC LIMIT ? OFFSET ?""",
                    (topic_id, limit, offset),
                )
        else:
            if status:
                if since:
                    cur.execute(
                        """SELECT id, topic_id, queue_id, title, slug, body, status, website, internal_pages, 
                           image_url, publish_date, metadata, created_at, updated_at
                           FROM articles WHERE status = ? AND created_at >= ?
                           ORDER BY created_at DESC LIMIT ? OFFSET ?""",
                        (status, since, limit, offset),
                    )
                else:
                    cur.execute(
                        """SELECT id, topic_id, queue_id, title, slug, body, status, website, internal_pages, 
                           image_url, publish_date, metadata, created_at, updated_at
                           FROM articles WHERE status = ?
                           ORDER BY created_at DESC LIMIT ? OFFSET ?""",
                        (status, limit, offset),
                    )
            else:
                cur.execute(
                    """SELECT id, topic_id, queue_id, title, slug, body, status, website, internal_pages, 
                       image_url, publish_date, metadata, created_at, updated_at
                       FROM articles
                       ORDER BY created_at DESC LIMIT ? OFFSET ?""",
                    (limit, offset),
                )
        rows = cur.fetchall()
    return [_row_to_dict(r) for r in rows]


def update(article_id, title=None, body=None, status=None, website=None, internal_pages=None, 
           image_url=None, publish_date=None, metadata=None):
    """Update an article."""
    updates = []
    params = []
    if title is not None:
        updates.append("title = ?")
        params.append(title)
    if body is not None:
        updates.append("body = ?")
        params.append(body)
    if status is not None:
        updates.append("status = ?")
        params.append(status)
    if website is not None:
        updates.append("website = ?")
        params.append(website)
    if internal_pages is not None:
        pages_json = json.dumps(internal_pages) if isinstance(internal_pages, list) else internal_pages
        updates.append("internal_pages = ?")
        params.append(pages_json)
    if image_url is not None:
        updates.append("image_url = ?")
        params.append(image_url)
    if publish_date is not None:
        updates.append("publish_date = ?")
        params.append(publish_date)
    if metadata is not None:
        updates.append("metadata = ?")
        params.append(json.dumps(metadata))
    if updates:
        updates.append("updated_at = datetime('now')")
        params.append(article_id)
        with get_cursor() as cur:
            cur.execute(f"UPDATE articles SET {', '.join(updates)} WHERE id = ?", params)


def count(topic_id=None, status=None):
    with get_cursor() as cur:
        if topic_id is not None:
            if status:
                cur.execute("SELECT COUNT(*) FROM articles WHERE topic_id = ? AND status = ?", (topic_id, status))
            else:
                cur.execute("SELECT COUNT(*) FROM articles WHERE topic_id = ?", (topic_id,))
        else:
            if status:
                cur.execute("SELECT COUNT(*) FROM articles WHERE status = ?", (status,))
            else:
                cur.execute("SELECT COUNT(*) FROM articles")
        return cur.fetchone()[0]


def topic_has_article(topic_id):
    with get_cursor() as cur:
        cur.execute("SELECT 1 FROM articles WHERE topic_id = ? LIMIT 1", (topic_id,))
        return cur.fetchone() is not None


def get_existing_image_urls():
    """Return set of all image_url values in articles (non-null, non-empty)."""
    with get_cursor() as cur:
        cur.execute("SELECT image_url FROM articles WHERE image_url IS NOT NULL AND image_url != ''")
        rows = cur.fetchall()
    return {row[0].strip() for row in rows if row[0] and row[0].strip()}


def _row_to_dict(row):
    """Convert DB row to dict. Handles both old (9 cols) and new (14 cols) schemas."""
    if len(row) >= 14:
        # New schema with all fields
        return {
            "id": row[0],
            "topic_id": row[1],
            "queue_id": row[2],
            "title": row[3],
            "slug": row[4],
            "body": row[5],
            "status": row[6],
            "website": row[7],
            "internal_pages": json.loads(row[8]) if row[8] else None,
            "image_url": row[9],
            "publish_date": row[10],
            "metadata": json.loads(row[11]) if row[11] else None,
            "created_at": row[12],
            "updated_at": row[13],
        }
    else:
        # Old schema (backward compatibility)
        return {
            "id": row[0],
            "topic_id": row[1],
            "queue_id": None,
            "title": row[2],
            "slug": row[3],
            "body": row[4],
            "status": row[5],
            "website": None,
            "internal_pages": None,
            "image_url": None,
            "publish_date": None,
            "metadata": json.loads(row[6]) if len(row) > 6 and row[6] else None,
            "created_at": row[7] if len(row) > 7 else None,
            "updated_at": row[8] if len(row) > 8 else None,
        }
