"""
Custom URL Collector
Uses Jina AI Reader for web pages, pdfplumber for PDFs.
"""

import httpx
import pdfplumber
import io
from typing import List, Dict

JINA_PREFIX = "https://r.jina.ai/"

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "text/html,application/pdf,*/*",
}

def _clean_jina_response(text: str) -> str:
    """Extract article content from Jina response."""
    # Jina always puts real content after 'Markdown Content:'
    if "Markdown Content:" in text:
        text = text.split("Markdown Content:")[-1]
    
    # Remove lines that are clearly navigation junk
    lines = text.split("\n")
    clean = [
        line for line in lines
        if len(line.strip()) > 40  # skip short nav items
        and not any(skip in line for skip in [
            "Follow Us", "Subscribe", "Sign In", "Newsletter",
            "Terms of Use", "Privacy Policy", "Advertisement",
            "![Image", "[![Image"  # skip image markdown
        ])
    ]
    
    return "\n".join(clean)[:3000]

async def fetch_custom_urls(issuer: dict) -> List[Dict]:
    results = []

    manual = issuer.get("manual_context", "")
    if manual:
        results.append({
            "type": "custom",
            "source": "Manual Research Material",
            "title": "Analyst-provided context",
            "summary": manual[:4000],
            "url": "",
            "date": "",
            "issuer": issuer["name"],
        })

    urls = issuer.get("custom_urls", [])
    if not urls:
        return results

    async with httpx.AsyncClient(timeout=30, headers=HEADERS, follow_redirects=True) as client:
        for url in urls:
            try:
                # First do a HEAD request to check content type
                head = await client.head(url)
                content_type = head.headers.get("content-type", "")

                if "pdf" in content_type.lower():
                    # ── PDF path ──────────────────────────────
                    text = await _extract_pdf(client, url)
                    source_type = "PDF"
                else:
                    # ── Web page path — use Jina ──────────────
                    resp = await client.get(JINA_PREFIX + url)
                    resp.raise_for_status()
                    text = _clean_jina_response(resp.text)
                    source_type = "Web"

                if len(text) < 100:
                    print(f"     ⚠️  Too little content from {url[:60]}")
                    continue

                results.append({
                    "type": "custom",
                    "source": url.split("/")[2],
                    "title": f"[{source_type}] {url.split('/')[2]}",
                    "summary": text,
                    "url": url,
                    "date": "",
                    "issuer": issuer["name"],
                })
                print(f"     🔗 Fetched [{source_type}]: {url[:60]}... ({len(text)} chars)")

            except Exception as e:
                print(f"     ⚠️  Failed: {url[:60]} → {e}")

    return results


async def _extract_pdf(client: httpx.AsyncClient, url: str) -> str:
    """Download a PDF and extract its text using pdfplumber."""
    resp = await client.get(url)
    resp.raise_for_status()

    text_parts = []
    with pdfplumber.open(io.BytesIO(resp.content)) as pdf:
        for page in pdf.pages[:6]:  # first 6 pages is enough for a rating rationale
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)

    full_text = "\n".join(text_parts)
    return full_text[:4000]  # cap at 4000 chars for LLM context