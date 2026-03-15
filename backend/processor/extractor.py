"""
Document Processor
Cleans, deduplicates, and formats raw collected sources into
a single LLM-ready context string.
"""

import re
from typing import List, Dict


MAX_ITEMS_PER_TYPE = 8       # max items per source type
MAX_CHARS_PER_ITEM = 600     # max chars per individual item
MAX_TOTAL_CHARS = 12000      # total context budget for LLM


def process_raw_sources(raw_sources: List[Dict]) -> str:
    """
    Takes raw collected items (news, filings, rating news) and
    returns a clean, structured context string for the LLM.
    """
    if not raw_sources:
        return "No recent data available."

    # Separate by type
    by_type: Dict[str, List[Dict]] = {}
    for item in raw_sources:
        t = item.get("type", "other")
        by_type.setdefault(t, []).append(item)

    sections = []

    # Process each type
    type_labels = {
        "news": "📰 FINANCIAL NEWS",
        "filing": "📋 CORPORATE FILINGS (BSE/NSE)",
        "rating": "⭐ CREDIT RATING NEWS",
        "pdf": "📄 DOCUMENTS / REPORTS",
        "custom": "🔗 CUSTOM SOURCES / RESEARCH MATERIAL",
    }   

    for type_key, label in type_labels.items():
        items = by_type.get(type_key, [])
        if not items:
            continue

        # Deduplicate by title similarity
        items = _deduplicate(items)
        items = items[:MAX_ITEMS_PER_TYPE]

        section_lines = [f"\n### {label}\n"]
        for item in items:
            title = _clean_text(item.get("title", ""))
            summary = _clean_text(item.get("summary", ""))
            source = item.get("source", "")
            date = item.get("date", "")[:16]  # trim to date only
            url = item.get("url", "")

            # Build item block
            block = f"**{title}**"
            if date:
                block += f" [{date}]"
            if source:
                block += f" — {source}"
            if summary and summary.lower() != title.lower():
                trimmed = summary[:MAX_CHARS_PER_ITEM]
                block += f"\n{trimmed}"
            if url:
                block += f"\nSource: {url}"

            section_lines.append(block)
            section_lines.append("")

        sections.append("\n".join(section_lines))

    context = "\n".join(sections)

    # Trim to fit within LLM context budget
    if len(context) > MAX_TOTAL_CHARS:
        context = context[:MAX_TOTAL_CHARS] + "\n\n[...truncated for length]"

    return context


def _clean_text(text: str) -> str:
    """Remove HTML tags, extra whitespace."""
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)          # strip HTML tags
    text = re.sub(r"&[a-z]+;", " ", text)          # strip HTML entities
    text = re.sub(r"\s+", " ", text).strip()       # collapse whitespace
    return text


def _deduplicate(items: List[Dict]) -> List[Dict]:
    """Remove near-duplicate items based on title similarity."""
    seen_titles = []
    unique = []
    for item in items:
        title = _clean_text(item.get("title", "")).lower()
        title_words = set(title.split())
        # Check overlap with existing titles
        is_dup = False
        for seen in seen_titles:
            overlap = len(title_words & seen) / max(len(title_words), 1)
            if overlap > 0.7:
                is_dup = True
                break
        if not is_dup:
            seen_titles.append(title_words)
            unique.append(item)
    return unique
