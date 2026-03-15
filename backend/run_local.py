"""
Local Runner (No Docker needed)
Run the full pipeline once immediately for testing.
Usage: python run_local.py
       python run_local.py --issuer RIL
"""

import asyncio
import argparse
import json
import sys
from datetime import date
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

from collector.news import fetch_news_for_issuer
from collector.filings import fetch_bse_filings
from collector.ratings import fetch_rating_news
from processor.extractor import process_raw_sources
from llm.analyst import generate_credit_update
from reporter.markdown import build_markdown_report
from reporter.pdf import build_pdf_report
from storage.db import init_db, save_report_metadata


REPORTS_DIR = Path("./reports")


async def run_for_issuer(issuer: dict):
    today = date.today().isoformat()
    name = issuer["name"]
    print(f"\n{'='*60}")
    print(f"  Processing: {name}")
    print(f"{'='*60}")

    news = await fetch_news_for_issuer(issuer)
    filings = await fetch_bse_filings(issuer)
    ratings = await fetch_rating_news(issuer)

    all_sources = news + filings + ratings
    print(f"\n  Total sources collected: {len(all_sources)}")

    if not all_sources:
        print("  ⚠️  No data found. Generating report with minimal context.")

    context = process_raw_sources(all_sources)
    print(f"  Context length: {len(context)} chars")

    update = await generate_credit_update(issuer, context, today)

    date_dir = REPORTS_DIR / today
    date_dir.mkdir(parents=True, exist_ok=True)
    slug = issuer["short"].lower()

    md_path = date_dir / f"{slug}.md"
    pdf_path = date_dir / f"{slug}.pdf"

    build_markdown_report(update, issuer, today, md_path)
    build_pdf_report(md_path, pdf_path)

    save_report_metadata(
        issuer=name,
        run_date=today,
        md_path=str(md_path),
        pdf_path=str(pdf_path),
        sources_count=len(all_sources),
        outlook=update.get("outlook", "Unknown"),
        has_rating_action=update.get("has_rating_action", False),
    )

    print(f"\n  ✅ Done! Reports saved to: {date_dir}/")
    print(f"     Outlook: {update.get('outlook')} | Quality: {update.get('data_quality')}")
    return update


async def main():
    parser = argparse.ArgumentParser(description="Bond Research AI — Local Runner")
    parser.add_argument("--issuer", help="Run for a single issuer (short code, e.g. RIL)")
    parser.add_argument("--all", action="store_true", help="Run for all active issuers")
    args = parser.parse_args()

    init_db()

    with open("issuers.json") as f:
        all_issuers = [i for i in json.load(f) if i.get("active")]

    if args.issuer:
        issuer = next((i for i in all_issuers if i["short"].lower() == args.issuer.lower()), None)
        if not issuer:
            print(f"❌ Issuer '{args.issuer}' not found. Available: {[i['short'] for i in all_issuers]}")
            sys.exit(1)
        await run_for_issuer(issuer)
    else:
        # Default: run first 2 issuers to save API costs during dev
        targets = all_issuers if args.all else all_issuers[:2]
        print(f"🚀 Running for {len(targets)} issuer(s)...")
        for issuer in targets:
            await run_for_issuer(issuer)

    print(f"\n🎉 All done! Check ./reports/{date.today().isoformat()}/")


if __name__ == "__main__":
    asyncio.run(main())
