"""Template-based article generator (no AI)."""
from generator.base import generate_article as _base

ARTICLE_TEMPLATE = """# {title}

This article covers the topic: **{title}**.

{description_block}

---
*Generated from trending topic. Source: {source_info}*
"""


def generate_article(topic: dict) -> dict:
    title = topic.get("title") or "Untitled"
    description = topic.get("description") or "No description available."
    description_block = description if description else "No description available."
    source_info = topic.get("source_name") or topic.get("metadata", {}).get("subreddit") or "various"
    body = ARTICLE_TEMPLATE.format(
        title=title,
        description_block=description_block[:2000],
        source_info=source_info,
    )
    return {
        "title": title,
        "body": body,
        "metadata": {"generator": "template"},
    }
