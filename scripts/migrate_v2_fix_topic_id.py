"""Migration v2 fix: Make topic_id nullable in articles table (SQLite workaround)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database.connection import DEFAULT_DB_PATH, get_connection


def migrate():
    conn = get_connection()
    try:
        cur = conn.cursor()
        
        # Check if topic_id is NOT NULL
        cur.execute("PRAGMA table_info(articles)")
        cols = cur.fetchall()
        topic_id_col = next((c for c in cols if c[1] == "topic_id"), None)
        existing_col_names = [c[1] for c in cols]
        
        if topic_id_col and topic_id_col[3] == 1:  # 1 means NOT NULL
            print("Making topic_id nullable...")
            
            # Step 1: Create new table with correct schema (topic_id nullable)
            cur.execute("""
                CREATE TABLE articles_new (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    topic_id INTEGER,
                    queue_id INTEGER,
                    title TEXT NOT NULL,
                    slug TEXT NOT NULL UNIQUE,
                    body TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'published', 'queued')),
                    website TEXT,
                    internal_pages TEXT,
                    image_url TEXT,
                    publish_date TEXT,
                    metadata TEXT,
                    created_at TEXT NOT NULL DEFAULT (datetime('now')),
                    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
                    FOREIGN KEY (topic_id) REFERENCES topics(id),
                    FOREIGN KEY (queue_id) REFERENCES article_queue(id)
                )
            """)
            
            # Step 2: Build column list for copy (only columns that exist in old table)
            base_cols = ["id", "topic_id", "title", "slug", "body", "status", "created_at", "updated_at"]
            optional_cols = ["queue_id", "website", "internal_pages", "image_url", "publish_date", "metadata"]
            
            cols_to_copy = [c for c in base_cols if c in existing_col_names]
            cols_to_copy.extend([c for c in optional_cols if c in existing_col_names])
            
            # Step 3: Copy data
            if cols_to_copy:
                cols_str = ", ".join(cols_to_copy)
                cur.execute(f"""
                    INSERT INTO articles_new ({cols_str})
                    SELECT {cols_str}
                    FROM articles
                """)
            
            # Step 4: Drop old table
            cur.execute("DROP TABLE articles")
            
            # Step 5: Rename new table
            cur.execute("ALTER TABLE articles_new RENAME TO articles")
            
            # Step 6: Recreate indexes
            cur.execute("CREATE INDEX IF NOT EXISTS idx_articles_topic ON articles(topic_id)")
            cur.execute("CREATE INDEX IF NOT EXISTS idx_articles_queue ON articles(queue_id)")
            cur.execute("CREATE INDEX IF NOT EXISTS idx_articles_status_created ON articles(status, created_at)")
            cur.execute("CREATE INDEX IF NOT EXISTS idx_articles_publish_date ON articles(publish_date)")
            cur.execute("CREATE INDEX IF NOT EXISTS idx_articles_slug ON articles(slug)")
            
            print("Migration complete: topic_id is now nullable.")
        else:
            print("topic_id is already nullable or migration not needed.")
        
        conn.commit()
        print("Migration v2 fix complete. Database at:", DEFAULT_DB_PATH)
    except Exception as e:
        conn.rollback()
        print(f"Migration failed: {e}")
        import traceback
        traceback.print_exc()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    migrate()
