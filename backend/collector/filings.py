"""
Corporate Filings Collector
Fetches announcements from BSE India API for each issuer.
"""

import httpx
from datetime import date, timedelta
from typing import List, Dict


BSE_ANNOUNCEMENTS_URL = (
    "https://api.bseindia.com/BseIndiaAPI/api/AnnSubCategoryGetData/w"
    "?strCat=-1&strPrevDate={prev_date}&strScrip={bse_code}"
    "&strSDate={start_date}&strSearch=P&strType=C"
)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; BondResearchBot/1.0)",
    "Referer": "https://www.bseindia.com/",
}


async def fetch_bse_filings(issuer: dict) -> List[Dict]:
    """
    Fetch recent corporate announcements from BSE for the given issuer.
    """
    results = []
    bse_code = issuer.get("bse_code")
    if not bse_code:
        return results

    today = date.today()
    start = today - timedelta(days=3)

    url = BSE_ANNOUNCEMENTS_URL.format(
        bse_code=bse_code,
        prev_date=today.strftime("%Y%m%d"),
        start_date=start.strftime("%Y%m%d"),
    )

    try:
        async with httpx.AsyncClient(timeout=15, headers=HEADERS) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            data = resp.json()

            announcements = data.get("Table", [])
            for ann in announcements[:10]:  # cap at 10 per issuer
                results.append({
                    "type": "filing",
                    "source": "BSE India",
                    "title": ann.get("HEADLINE", ""),
                    "summary": ann.get("HEADLINE", ""),
                    "url": f"https://www.bseindia.com/xml-data/corpfiling/AttachLive/{ann.get('ATTACHMENTNAME', '')}",
                    "date": ann.get("NEWS_DT", ""),
                    "issuer": issuer["name"],
                    "category": ann.get("CATEGORYNAME", ""),
                })

    except httpx.HTTPStatusError as e:
        print(f"     ⚠️  BSE API HTTP error for {issuer['name']}: {e.response.status_code}")
    except Exception as e:
        print(f"     ⚠️  BSE API error for {issuer['name']}: {e}")

    print(f"     📋 Filings: {len(results)} announcements for {issuer['name']}")
    return results
