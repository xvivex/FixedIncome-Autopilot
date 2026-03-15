"""
Credit Rating News Collector
Scrapes rating-related news from CRISIL, ICRA, CARE via Google News RSS.
Playwright is available for JS-heavy pages when needed.
"""

import feedparser
from datetime import datetime, timedelta
from typing import List, Dict


RATING_AGENCIES = ["CRISIL", "ICRA", "CARE Ratings", "Moody's", "Fitch", "India Ratings"]
LOOKBACK_DAYS = 7  # ratings actions are less frequent, look back further


def _is_recent(entry, days=LOOKBACK_DAYS) -> bool:
    try:
        published = datetime(*entry.published_parsed[:6])
        return published >= datetime.utcnow() - timedelta(days=days)
    except Exception:
        return True


async def fetch_rating_news(issuer: dict) -> List[Dict]:
    """
    Search for rating actions and credit news for the issuer across rating agencies.
    Uses Google News RSS with targeted queries.
    """
    results = []
    name = issuer["name"]

    queries = [
        f"{name} CRISIL rating",
        f"{name} ICRA rating",
        f"{name} CARE rating credit",
        f"{name} credit outlook upgrade downgrade",
    ]

    for query in queries:
        url = (
            f"https://news.google.com/rss/search"
            f"?q={_encode(query)}&hl=en-IN&gl=IN&ceid=IN:en"
        )
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries:
                if not _is_recent(entry):
                    continue

                title = entry.get("title", "")
                summary = entry.get("summary", "")
                combined = (title + " " + summary).lower()

                # Only keep if it mentions a rating agency or rating action
                rating_signals = ["crisil", "icra", "care", "moody", "fitch", "rating",
                                   "upgrade", "downgrade", "watch", "outlook", "default"]
                if not any(sig in combined for sig in rating_signals):
                    continue

                results.append({
                    "type": "rating",
                    "source": "Rating News",
                    "title": title,
                    "summary": summary,
                    "url": entry.get("link", ""),
                    "date": entry.get("published", ""),
                    "issuer": name,
                    "query": query,
                })
        except Exception as e:
            print(f"     ⚠️  Rating news error for query '{query}': {e}")

    # Deduplicate by URL
    seen = set()
    unique = []
    for item in results:
        if item["url"] not in seen:
            seen.add(item["url"])
            unique.append(item)

    print(f"     ⭐ Ratings: {len(unique)} items for {name}")
    return unique


def _encode(text: str) -> str:
    from urllib.parse import quote
    return quote(text)
