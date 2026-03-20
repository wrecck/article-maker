"""Collect trending topics from enabled sources and persist to DB."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

# Load .env so REDDIT_* and other vars are available (script dir and cwd)
try:
    from dotenv import load_dotenv
    _root = Path(__file__).resolve().parent
    if (_root / ".env").exists():
        load_dotenv(_root / ".env")
    else:
        load_dotenv(Path.cwd() / ".env")
except ImportError:
    pass

from models import settings as settings_model
from models import sources as sources_model
from models import topics as topics_model

# Import fetchers by name
from bot import google_trends
from bot import reddit_fetcher

FETCHERS = {
    "google_trends": google_trends,
    "reddit": reddit_fetcher,
}


def main():
    settings = settings_model.get_all()
    if not settings:
        settings = {"keywords": ["build app for business"], "geo": "US"}
    enabled = sources_model.get_enabled()
    total = 0
    for src in enabled:
        name = src["name"]
        if name not in FETCHERS:
            continue
        mod = FETCHERS[name]
        try:
            items = mod.fetch_trending(src["config"], settings)
        except Exception as e:
            print(f"Error fetching {name}: {e}")
            continue
        for item in items:
            external_id = item.get("external_id")
            if external_id:
                topics_model.upsert_by_source_external(
                    source_id=src["id"],
                    external_id=external_id,
                    title=item["title"],
                    description=item.get("description"),
                    url=item.get("url"),
                    score=item.get("score"),
                    metadata=item.get("metadata"),
                )
            else:
                topics_model.insert(
                    source_id=src["id"],
                    title=item["title"],
                    description=item.get("description"),
                    url=item.get("url"),
                    score=item.get("score"),
                    metadata=item.get("metadata"),
                )
            total += 1
        print(f"{name}: {len(items)} topics")
        if len(items) == 0 and name == "reddit":
            print("  -> Reddit needs REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET in .env or in Settings.")
        elif len(items) == 0 and name == "google_trends":
            print("  -> Google Trends returned 0 topics. Set BOT_DEBUG=1 and run again to see details, or try later.")
    print(f"Total topics collected: {total}")


if __name__ == "__main__":
    main()
