"""Google Trends fetcher using pytrends. USA-focused, top 5 queries only."""
import os
import time
from typing import Any, Dict, List

# Only take top 5 queries (like Google Trends "Top queries" in the UI)
TOP_QUERIES_LIMIT = 5
DEBUG = os.environ.get("BOT_DEBUG", "").lower() in ("1", "true", "yes")

try:
    from pytrends.request import TrendReq
except ImportError:
    TrendReq = None


def fetch_trending(config: Dict[str, Any], settings: Dict[str, Any]) -> List[Dict[str, Any]]:
    if TrendReq is None:
        if DEBUG:
            print("[google_trends] pytrends not installed")
        return []
    keywords = settings.get("keywords") or ["build app for business"]
    # USA only: default to US if not set
    geo = (settings.get("geo") or "US").strip().upper() or "US"
    if geo == "USA":
        geo = "US"
    # Use "today 3-m" by default (more reliable than "now 1-d" which can return empty)
    timeframe = config.get("timeframe", "today 3-m")
    hl = "en-US"
    tz = 360

    pytrends = TrendReq(hl=hl, tz=tz)
    results = []

    # Related queries (Top queries) for each keyword — top 5 only
    for kw in keywords[:5]:
        try:
            pytrends.build_payload([kw], timeframe=timeframe, geo=geo or "US")
            related = pytrends.related_queries()
            if kw not in related or related[kw] is None:
                if DEBUG:
                    print(f"[google_trends] related_queries: no data for keyword '{kw}'")
                time.sleep(1)
                continue
            if related[kw].get("top") is None:
                if DEBUG:
                    print(f"[google_trends] related_queries: no 'top' for keyword '{kw}'")
                time.sleep(1)
                continue
            df = related[kw]["top"]
            if not df.empty:
                    cols = list(df.columns)
                    qcol = "query" if "query" in cols else (cols[0] if cols else None)
                    vcol = "value" if "value" in cols else (cols[1] if len(cols) > 1 else None)
                    for _, row in df.head(TOP_QUERIES_LIMIT).iterrows():
                        title = str(row[qcol]) if qcol else str(row.iloc[0])
                        try:
                            score = float(row[vcol]) if vcol and vcol in row else None
                        except (TypeError, ValueError):
                            score = None
                        ext_id = f"gt_related_{kw}_{title}".replace(" ", "_")[:200]
                        results.append({
                            "title": title[:500],
                            "description": f"Related to: {kw}",
                            "url": None,
                            "score": score,
                            "external_id": ext_id,
                            "metadata": {"keyword": kw, "type": "related_query"},
                        })
            else:
                if DEBUG:
                    print(f"[google_trends] related_queries: empty dataframe for '{kw}'")
            time.sleep(1)
        except Exception as e:
            if DEBUG:
                print(f"[google_trends] related_queries error for '{kw}': {e}")
            continue

    # Fallback: add keywords as topics with interest_over_time so we get at least something
    if not results and keywords:
        try:
            pytrends.build_payload(keywords[:5], timeframe=timeframe, geo=geo or "US")
            iot = pytrends.interest_over_time()
            if iot is not None and not iot.empty and "isPartial" in iot.columns:
                iot = iot.drop(columns=["isPartial"], errors="ignore")
            if iot is not None and not iot.empty:
                for kw in keywords[:5]:
                    if kw in iot.columns:
                        results.append({
                            "title": kw,
                            "description": f"Keyword: {kw}",
                            "url": None,
                            "score": float(iot[kw].iloc[-1]) if len(iot) else None,
                            "external_id": f"gt_kw_{kw.replace(' ', '_')}"[:200],
                            "metadata": {"keyword": kw, "type": "interest_over_time"},
                        })
            elif DEBUG:
                print("[google_trends] interest_over_time: empty or failed")
        except Exception as e:
            if DEBUG:
                print(f"[google_trends] interest_over_time error: {e}")

    # Trending searches (USA) — top 5 only
    try:
        trending_df = pytrends.trending_searches(pn="united_states")
        if trending_df is not None and not trending_df.empty:
            for i, row in enumerate(trending_df.head(TOP_QUERIES_LIMIT).itertuples(index=False)):
                query = getattr(row, "_0", getattr(row, "query", str(row)[:500]))
                if isinstance(query, bytes):
                    query = query.decode("utf-8", errors="replace")
                query = str(query)[:500]
                results.append({
                    "title": query,
                    "description": "Trending search",
                    "url": None,
                    "score": 100 - i,
                    "external_id": f"gt_trend_{query.replace(' ', '_')}"[:200],
                    "metadata": {"type": "trending_search"},
                })
        elif DEBUG:
            print("[google_trends] trending_searches: empty or failed")
    except Exception as e:
        if DEBUG:
            print(f"[google_trends] trending_searches error: {e}")

    return results
