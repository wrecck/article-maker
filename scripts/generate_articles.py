"""Cron script: generate articles from queue using OpenAI and Pexels."""
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Load .env so OPENAI_API_KEY and PEXELS_API_KEY are available
try:
    from dotenv import load_dotenv
    _root = Path(__file__).resolve().parent.parent
    if (_root / ".env").exists():
        load_dotenv(_root / ".env")
    else:
        load_dotenv(Path.cwd() / ".env")
except ImportError:
    pass

from models import articles as articles_model
from models import article_queue as queue_model
from models import settings as settings_model
from generator import openai_gen
from generator import pexels


def calculate_publish_date(articles_per_day: int, days_interval: int, existing_count: int) -> str:
    """Calculate publish_date based on settings and existing published articles."""
    # Get the latest publish_date or use today
    latest = articles_model.list_paginated(limit=1, status="published")
    if latest and latest[0].get("publish_date"):
        base_date = datetime.fromisoformat(latest[0]["publish_date"].replace("Z", "+00:00"))
        if base_date.tzinfo:
            base_date = base_date.replace(tzinfo=None)
    else:
        base_date = datetime.now()
    
    # Calculate days to add based on interval and how many articles we've generated today
    days_to_add = days_interval
    return (base_date + timedelta(days=days_to_add)).strftime("%Y-%m-%d")


def main():
    # Get article settings
    articles_per_day = int(settings_model.get("articles_per_day") or 1)
    days_interval = int(settings_model.get("days_interval") or 1)
    word_count = int(settings_model.get("word_count") or 700)
    
    # Get queued items
    queue_items = queue_model.get_queued(limit=articles_per_day)
    
    if not queue_items:
        print("No items in queue.")
        return
    
    print(f"Processing {len(queue_items)} items from queue...")
    
    created = 0
    for item in queue_items:
        try:
            queue_model.mark_processing(item["id"])
            
            # Generate article with OpenAI
            print(f"Generating article: {item['title']}")
            content = openai_gen.generate_article(
                title=item["title"],
                word_count=word_count,
                internal_pages=item.get("internal_pages") or [],
                website=item.get("website"),
            )
            
            # Get image from Pexels (skip URLs already used in articles)
            image_url = None
            pexels_query = item["title"]  # Default to title
            try:
                existing_image_urls = articles_model.get_existing_image_urls()
                image_url, pexels_query = pexels.get_image_url(item["title"], exclude_urls=existing_image_urls)
                if image_url:
                    print(f"  Found image: {image_url} (search: {pexels_query})")
                elif existing_image_urls:
                    print(f"  No unused Pexels image for this query (all results already in use)")
            except Exception as e:
                print(f"  Image fetch failed: {e}")
            
            # Calculate publish_date
            existing_count = articles_model.count(status="published")
            publish_date = calculate_publish_date(articles_per_day, days_interval, existing_count)
            
            # Update metadata with Pexels search query
            metadata = content.get("metadata") or {}
            if image_url:
                metadata["pexels_search_query"] = pexels_query
            
            # Create article
            article_id = articles_model.insert(
                queue_id=item["id"],
                title=content["title"],
                body=content["body"],
                status="published",
                website=item.get("website"),
                internal_pages=item.get("internal_pages") or [],
                image_url=image_url,
                publish_date=publish_date,
                metadata=metadata,
            )
            
            queue_model.mark_completed(item["id"])
            created += 1
            print(f"  Created article ID: {article_id}, publish_date: {publish_date}")
            
        except Exception as e:
            print(f"Error processing queue item {item['id']}: {e}")
            queue_model.mark_failed(item["id"])
    
    print(f"Generated {created} articles from {len(queue_items)} queue items.")


if __name__ == "__main__":
    main()
