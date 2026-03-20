"""Article generator interface: generate_article(topic) -> ArticleContent."""
from typing import Any, Dict


def generate_article(topic: Dict[str, Any]) -> Dict[str, Any]:
    """
    Override in each implementation. Topic has: id, title, description, url, score, metadata, ...
    Return: {"title": str, "body": str, "slug": optional str, "metadata": optional dict}
    """
    raise NotImplementedError
