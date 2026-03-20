"""Reddit fetcher using PRAW (hot/rising from configured subreddits)."""
import os
from pathlib import Path
from typing import Any, Dict, List

try:
    import praw
except ImportError:
    praw = None


def _load_dotenv_if_needed():
    """Load .env from project root so REDDIT_* vars are available when run_bot runs from any cwd."""
    if os.environ.get("REDDIT_CLIENT_ID"):
        return
    try:
        from dotenv import load_dotenv
        project_root = Path(__file__).resolve().parent.parent
        for p in [project_root / ".env", Path.cwd() / ".env"]:
            if p.exists():
                load_dotenv(p, override=False)
                break
    except ImportError:
        pass


def fetch_trending(config: Dict[str, Any], settings: Dict[str, Any]) -> List[Dict[str, Any]]:
    print("[reddit_fetcher] fetch_trending called", flush=True)
    if praw is None:
        print("[reddit_fetcher] praw is None, returning empty", flush=True)
        return []
    print("[reddit_fetcher] praw available, loading dotenv...", flush=True)
    _load_dotenv_if_needed()
    print("[reddit_fetcher] os.environ REDDIT_CLIENT_ID:", os.environ.get("REDDIT_CLIENT_ID", "(not in env)"), flush=True)
    print("[reddit_fetcher] os.environ REDDIT_CLIENT_SECRET:", "***" if os.environ.get("REDDIT_CLIENT_SECRET") else "(not in env)", flush=True)
    print("[reddit_fetcher] config client_id:", config.get("client_id", "(not in config)"), flush=True)
    # Prefer config (from DB/Settings), then fall back to .env / environment
    client_id = (config.get("client_id") or "").strip() or os.environ.get("REDDIT_CLIENT_ID", "")
    client_secret = (config.get("client_secret") or "").strip() or os.environ.get("REDDIT_CLIENT_SECRET", "")
    user_agent = (config.get("user_agent") or "").strip() or os.environ.get("REDDIT_USER_AGENT", "article_maker_bot/1.0")
    subreddit_names = config.get("subreddits") or ["Entrepreneur", "startups", "webdev"]
    print("[reddit_fetcher] final client_id:", "set" if client_id else "(not set)", flush=True)
    print("[reddit_fetcher] final client_secret:", "set" if client_secret else "(not set)", flush=True)
    if not client_id or not client_secret:
        print("[reddit_fetcher] Missing credentials, returning empty", flush=True)
        return []

    reddit = praw.Reddit(
        client_id=client_id,
        client_secret=client_secret,
        user_agent=user_agent,
    )
    results = []
    seen = set()

    for sub_name in subreddit_names[:10]:
        try:
            sub = reddit.subreddit(sub_name)
            for submission in sub.hot(limit=15):
                tid = submission.id
                if tid in seen:
                    continue
                seen.add(tid)
                results.append({
                    "title": submission.title[:500],
                    "description": (submission.selftext or "")[:1000] if submission.selftext else None,
                    "url": submission.url,
                    "score": float(submission.score),
                    "external_id": f"reddit_{tid}",
                    "metadata": {"subreddit": sub_name, "permalink": submission.permalink},
                })
        except Exception:
            continue

    return results
