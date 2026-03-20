"""Base interface for topic fetchers: fetch_trending() -> list of topic dicts."""
from typing import List, Dict, Any


def fetch_trending(config: Dict[str, Any], settings: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Override in each source. Return list of:
    - title (required)
    - description (optional)
    - url (optional)
    - score (optional)
    - external_id (optional, for dedup)
    - metadata (optional dict)
    """
    raise NotImplementedError
