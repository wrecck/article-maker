"""Seed default settings and sources for topic collection (business/software focus)."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import ADMIN_USERNAME, ADMIN_PASSWORD
from models import settings as settings_model
from models import sources as sources_model
from models import users as users_model

# Default keywords: people who want/need to build software/apps/website for business
DEFAULT_KEYWORDS = [
    "build app for business",
    "startup ideas",
    "looking for websites",
    "create website for small business",
    "app development for startups",
]

DEFAULT_GEO = "US"
DEFAULT_TARGET_WEBSITE = ""

# Reddit subreddits relevant to business software/apps/websites
DEFAULT_REDDIT_SUBREDDITS = ["Entrepreneur", "startups", "webdev", "SaaS", "smallbusiness"]


def seed_settings():
    settings_model.set("keywords", DEFAULT_KEYWORDS)
    settings_model.set("target_website", DEFAULT_TARGET_WEBSITE)
    settings_model.set("geo", DEFAULT_GEO)
    settings_model.set("article_generator", "template")
    print("Settings seeded.")


def seed_sources():
    # Google Trends: no API key; config can hold timeframe/geo overrides later
    sources_model.upsert("google_trends", enabled=True, config={"timeframe": "today 3-m"})
    # Reddit: credentials from env (REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET, REDDIT_USER_AGENT)
    sources_model.upsert(
        "reddit",
        enabled=False,
        config={
            "subreddits": DEFAULT_REDDIT_SUBREDDITS,
            "client_id": os.environ.get("REDDIT_CLIENT_ID", ""),
            "client_secret": os.environ.get("REDDIT_CLIENT_SECRET", ""),
            "user_agent": os.environ.get("REDDIT_USER_AGENT", "article_maker_bot/1.0"),
        },
    )
    print("Sources seeded (reddit credentials from env).")


def seed_admin():
    if ADMIN_PASSWORD:
        users_model.ensure_admin(ADMIN_USERNAME, ADMIN_PASSWORD)
        print("Admin user ensured.")
    else:
        users_model.ensure_admin("admin", "admin")
        print("Default admin (admin/admin) created. Set ADMIN_PASSWORD in env for production.")


if __name__ == "__main__":
    seed_settings()
    seed_sources()
    seed_admin()
