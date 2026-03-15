"""
News Collector
Fetches financial news for each issuer from Google News RSS and ET Markets.
"""

import feedparser
import httpx
from datetime import datetime, timedelta
from typing import List, Dict


# How far back to look (in days)
LOOKBACK_DAYS = 2


def _is_recent(entry) -> bool:
    """Check if feed entry is within our lookback window."""
    try:
        published = datetime(*entry.published_parsed[:6])
        return published >= datetime.utcnow() - timedelta(days=LOOKBACK_DAYS)
    except Exception:
        return True  # include if date parsing fails


async def fetch_news_for_issuer(issuer: dict) -> List[Dict]:
    """
    Fetch news articles for an issuer from multiple RSS sources.
    Returns a list of raw source dicts with title, summary, url, source, date.
    """
    results = []
    keywords = issuer.get("keywords", [issuer["name"]])
    primary_keyword = keywords[0]

    sources = [
        # Google News RSS (no API key needed)
        f"https://news.google.com/rss/search?q={_encode(primary_keyword)}+bond+credit+rating&hl=en-IN&gl=IN&ceid=IN:en",
        f"https://news.google.com/rss/search?q={_encode(primary_keyword)}+NCD+debenture&hl=en-IN&gl=IN&ceid=IN:en",
        # Economic Times
        f"https://economictimes.indiatimes.com/rssfeedsdefault.cms",
    ]

    for url in sources:
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries:
                if not _is_recent(entry):
                    continue
                # Filter: only include if any keyword appears in title/summary
                text = (entry.get("title", "") + " " + entry.get("summary", "")).lower()
                if not any(kw.lower() in text for kw in keywords):
                    continue

                results.append({
                    "type": "news",
                    "source": feed.feed.get("title", url),
                    "title": entry.get("title", ""),
                    "summary": entry.get("summary", ""),
                    "url": entry.get("link", ""),
                    "date": entry.get("published", ""),
                    "issuer": issuer["name"],
                })
        except Exception as e:
            print(f"     ⚠️  News fetch error ({url[:60]}...): {e}")

    print(f"     📰 News: {len(results)} articles for {issuer['name']}")
    return results


def _encode(text: str) -> str:
    """URL-encode a search query."""
    from urllib.parse import quote
    return quote(text)
