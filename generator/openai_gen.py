"""OpenAI article generator with SEO focus and internal linking."""
import os
import re
from pathlib import Path
from typing import Any, Dict, List

# Load .env if not already loaded
try:
    from dotenv import load_dotenv
    if not os.environ.get("OPENAI_API_KEY"):
        project_root = Path(__file__).resolve().parent.parent
        for p in [project_root / ".env", Path.cwd() / ".env"]:
            if p.exists():
                load_dotenv(p, override=False)
                break
except ImportError:
    pass

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None


def _word_count_from_html(html: str) -> int:
    """Count words in HTML: strip tags, normalize whitespace, count tokens. No spaces counted as words."""
    text = re.sub(r"<[^>]+>", " ", html)
    text = re.sub(r"\s+", " ", text).strip()
    return len([w for w in text.split() if w]) if text else 0


def _clean_article_html(html: str) -> str:
    """Remove excessive line breaks and spaces from generated HTML."""
    if not html or not html.strip():
        return html
    # Collapse multiple newlines and spaces between tags into single newline
    html = re.sub(r">\s*\n\s*\n+(\s*)<", r">\n\1<", html)
    # Collapse 3+ newlines anywhere to max 2
    html = re.sub(r"\n{3,}", "\n\n", html)
    # Remove newlines inside tags (e.g. <p\n>)
    html = re.sub(r"<\s*\n\s*", "<", html)
    html = re.sub(r"\s*\n\s*>", ">", html)
    # Collapse multiple spaces to one (except in pre/code if we had them)
    html = re.sub(r"[^\S\n]+", " ", html)
    # Trim each line and remove lines that are only whitespace
    lines = [line.strip() for line in html.split("\n") if line.strip()]
    # Rejoin with single newline between block elements only
    html = "\n".join(lines)
    return html.strip()


def generate_article(title: str, word_count: int = 700, internal_pages: List[str] = None, website: str = None) -> Dict[str, Any]:
    """Generate SEO-optimized article using OpenAI."""
    if OpenAI is None:
        raise ImportError("openai package not installed. Run: pip install openai")
    
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY not set in environment. Add it to .env file or set as environment variable.")
    
    client = OpenAI(api_key=api_key)
    
    # Build internal links section for prompt
    internal_links_text = ""
    if internal_pages and len(internal_pages) > 0:
        internal_links_text = "\n\nCRITICAL - Internal Linking Requirements:\n"
        internal_links_text += "You MUST embed 2-4 internal links as actual HTML <a> tags within the article body.\n"
        internal_links_text += "Use these URLs for internal linking:\n"
        for page in internal_pages[:10]:  # Limit to 10 pages
            internal_links_text += f"- {page}\n"
        internal_links_text += "\nEmbed these links naturally within paragraphs where relevant. Use descriptive anchor text that matches the context. Example: <a href=\"https://example.com/page\">descriptive anchor text</a>"
    
    # SEO-focused prompt with strict word count and compact HTML
    prompt = f"""Write a comprehensive, SEO-optimized article titled "{title}".

STRICT Requirements:
- Word count: The visible text (excluding HTML tags) MUST be at least {word_count} words. Count only the actual words a reader sees. Do not pad with extra line breaks or spaces.
- Output COMPACT HTML: use single newlines between tags only. No blank lines between paragraphs. No excessive <br> or empty <p> tags.
- Write in a clear, engaging, and informative style
- Use proper heading structure (H2, H3) for SEO
- Include relevant keywords naturally throughout the content
- Write for humans first, but optimize for search engines
- Use short paragraphs and bullet points where appropriate
- End with a strong conclusion that summarizes key points{internal_links_text}
- Make it sound and look like a human wrote it.

Format: HTML with headings (<h2>, <h3>), paragraphs (<p>), lists (<ul>, <ol>). One newline between elements only.

CRITICAL: Deliver at least {word_count} words of visible text. Word count = number of words in the text content only, not spaces or tags."""

    try:
        response = client.chat.completions.create(
            model="gpt-4.1",  # or "gpt-4" for better quality
            messages=[
                {"role": "system", "content": "You are an expert SEO content writer specializing in creating high-quality, search-engine-optimized articles that rank well and provide value to readers."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=int(word_count * 1.5),  # Allow some buffer
        )
        
        body = response.choices[0].message.content.strip()
        # Clean excessive line breaks and spaces
        body = _clean_article_html(body)
        # Count words: visible text only, normalized whitespace (no spaces counted as words)
        word_count_actual = _word_count_from_html(body)
        word_count_diff = word_count - word_count_actual

        # If under target by more than 50 words, try once to extend
        if word_count_diff > 50:
            print(f"  Warning: Generated article has {word_count_actual} words (target: {word_count}). Regenerating for length...")
            adjusted_prompt = f"""Expand this article so the visible text is at least {word_count} words. Current word count: {word_count_actual} words.

Article to expand (keep all internal links and structure):
{body}

Requirements:
- Add at least {word_count_diff} more words of valuable content. Total visible text must be at least {word_count} words.
- Use compact HTML: single newlines between elements only. No extra blank lines.
- Maintain all internal links and quality. Add new paragraphs or expand sections naturally.

Return only the expanded article in HTML format."""
            try:
                response2 = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": "You are an expert editor who expands articles while keeping quality and all links. Output compact HTML."},
                        {"role": "user", "content": adjusted_prompt}
                    ],
                    temperature=0.6,
                    max_tokens=int(word_count * 2),
                )
                body = response2.choices[0].message.content.strip()
                body = _clean_article_html(body)
                word_count_actual = _word_count_from_html(body)
                print(f"  Regenerated: {word_count_actual} words (target: {word_count})")
            except Exception as e:
                print(f"  Regeneration failed: {e}, using original")
        elif word_count_actual < word_count and word_count_diff > 0:
            print(f"  Note: Article has {word_count_actual} words (target: {word_count})")

        return {
            "title": title,
            "body": body,
            "metadata": {
                "generator": "openai",
                "model": "gpt-4.1",
                "word_count_target": word_count,
                "word_count_actual": word_count_actual,
                "has_internal_links": bool(internal_pages),
            },
        }
    except Exception as e:
        raise Exception(f"OpenAI generation failed: {str(e)}")
