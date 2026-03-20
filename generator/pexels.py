"""Pexels API integration for article images."""
import os
from pathlib import Path
import requests
from typing import Optional, Tuple

# Load .env if not already loaded
try:
    from dotenv import load_dotenv
    if not os.environ.get("PEXELS_API_KEY"):
        project_root = Path(__file__).resolve().parent.parent
        for p in [project_root / ".env", Path.cwd() / ".env"]:
            if p.exists():
                load_dotenv(p, override=False)
                break
except ImportError:
    pass


def get_image_url(query: str, exclude_urls: Optional[set] = None) -> Tuple[Optional[str], str]:
    """Get a relevant image URL from Pexels for the given query.
    Skips any URL that is in exclude_urls (e.g. already used in articles table).

    Returns:
        tuple: (image_url, search_query) - image URL and the search query used
    """
    api_key = os.environ.get("PEXELS_API_KEY")
    if not api_key:
        return None, query

    exclude_urls = exclude_urls or set()

    try:
        url = "https://api.pexels.com/v1/search"
        headers = {"Authorization": api_key}
        params = {"query": query, "per_page": 15, "orientation": "landscape"}

        response = requests.get(url, headers=headers, params=params, timeout=10)
        if response.status_code != 200 or not response.json().get("photos"):
            return None, query

        data = response.json()
        for photo in data["photos"]:
            image_url = photo["src"].get("large") or photo["src"].get("original")
            if image_url and image_url not in exclude_urls:
                return image_url, query
        return None, query
    except Exception:
        return None, query
