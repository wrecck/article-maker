"""Migration v2: Add article queue, publish_date, website, internal_pages, image_url."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database.connection import DEFAULT_DB_PATH, get_connection


def migrate():
    conn = get_connection()
    try:
        cur = conn.cursor()
        
        # Create article_queue table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS article_queue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                website TEXT,
                internal_pages TEXT,
                status TEXT NOT NULL DEFAULT 'queued' CHECK (status IN ('queued', 'processing', 'completed', 'failed')),
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                processed_at TEXT
            )
        """)
        
        # Add new columns to articles (if they don't exist)
        # SQLite doesn't support ALTER TABLE ADD COLUMN IF NOT EXISTS, so we check first
        cur.execute("PRAGMA table_info(articles)")
        existing_cols = [row[1] for row in cur.fetchall()]
        
        if 'queue_id' not in existing_cols:
            cur.execute("ALTER TABLE articles ADD COLUMN queue_id INTEGER REFERENCES article_queue(id)")
        if 'website' not in existing_cols:
            cur.execute("ALTER TABLE articles ADD COLUMN website TEXT")
        if 'internal_pages' not in existing_cols:
            cur.execute("ALTER TABLE articles ADD COLUMN internal_pages TEXT")
        if 'image_url' not in existing_cols:
            cur.execute("ALTER TABLE articles ADD COLUMN image_url TEXT")
        if 'publish_date' not in existing_cols:
            cur.execute("ALTER TABLE articles ADD COLUMN publish_date TEXT")
        
        # Make topic_id nullable (articles can come from queue)
        # SQLite doesn't support MODIFY COLUMN, so we'd need to recreate the table
        # For now, we'll allow NULL topic_id in application logic
        
        # Update status check constraint (add 'queued')
        # SQLite doesn't support ALTER TABLE MODIFY CHECK, so constraint is soft
        
        # Add indexes
        cur.execute("CREATE INDEX IF NOT EXISTS idx_articles_queue ON articles(queue_id)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_articles_publish_date ON articles(publish_date)")
        
        conn.commit()
        print("Migration v2 complete. Database at:", DEFAULT_DB_PATH)
    finally:
        conn.close()


if __name__ == "__main__":
    migrate()
