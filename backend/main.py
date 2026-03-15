"""
Bond Credit Research AI — FastAPI Backend
Entry point for all endpoints called by n8n and the scheduler.
"""

import json
import os
from datetime import date
from pathlib import Path
from typing import Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from collector.custom_urls import fetch_custom_urls
from collector.news import fetch_news_for_issuer
from collector.filings import fetch_bse_filings
from collector.ratings import fetch_rating_news
from processor.extractor import process_raw_sources
from llm.analyst import generate_credit_update
from reporter.markdown import build_markdown_report
from reporter.pdf import build_pdf_report
from storage.db import (
    init_db,
    save_report_metadata,
    get_reports_index,
    get_report_by_issuer_date,
)

load_dotenv()

app = FastAPI(
    title="Bond Credit Research AI",
    description="Automated daily credit research for Indian bond issuers",
    version="1.0.0",
)

REPORTS_DIR = Path(os.getenv("REPORTS_DIR", "./reports"))
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

scheduler = AsyncIOScheduler()


# ─────────────────────────────────────────────
# Startup & Shutdown
# ─────────────────────────────────────────────

@app.on_event("startup")
async def startup_event():
    init_db()
    # Schedule daily run at 6:30 AM
    scheduler.add_job(run_daily_pipeline, "cron", hour=6, minute=30)
    scheduler.start()
    print("✅ Backend started. Scheduler running.")


@app.on_event("shutdown")
async def shutdown_event():
    scheduler.shutdown()


# ─────────────────────────────────────────────
# Core Pipeline
# ─────────────────────────────────────────────

async def run_daily_pipeline():
    """Main pipeline: collect → process → analyze → report for all issuers."""
    with open("issuers.json") as f:
        issuers = [i for i in json.load(f) if i.get("active")]

    today = date.today().isoformat()
    print(f"\n🚀 Starting daily pipeline for {today} | {len(issuers)} issuers")

    for issuer in issuers:
        try:
            await run_pipeline_for_issuer(issuer, today)
        except Exception as e:
            print(f"❌ Error processing {issuer['name']}: {e}")

    print(f"\n✅ Daily pipeline complete for {today}")


async def run_pipeline_for_issuer(issuer: dict, run_date: str):
    """Full pipeline for a single issuer."""
    name = issuer["name"]
    print(f"  ⏳ Processing: {name}")

    # 1. Collect raw data from all sources
    news_items = await fetch_news_for_issuer(issuer)
    filings = await fetch_bse_filings(issuer)
    rating_news = await fetch_rating_news(issuer)
    custom_urls = await fetch_custom_urls(issuer)

    raw_sources = news_items + filings + rating_news + custom_urls
    print(f"     📥 Collected {len(raw_sources)} raw items")

    if not raw_sources:
        print(f"     ⚠️  No data found for {name}, skipping.")
        return

    # 2. Process and extract clean text
    processed_context = process_raw_sources(raw_sources)

    # 3. LLM analysis
    credit_update = await generate_credit_update(issuer, processed_context, run_date)

    # 4. Generate reports
    date_dir = REPORTS_DIR / run_date
    date_dir.mkdir(parents=True, exist_ok=True)

    slug = issuer["short"].lower()
    md_path = date_dir / f"{slug}.md"
    pdf_path = date_dir / f"{slug}.pdf"

    build_markdown_report(credit_update, issuer, run_date, md_path)
    build_pdf_report(md_path, pdf_path)

    # 5. Save metadata to DB
    save_report_metadata(
        issuer=name,
        run_date=run_date,
        md_path=str(md_path),
        pdf_path=str(pdf_path),
        sources_count=len(raw_sources),
        outlook=credit_update.get("outlook", "Unknown"),
        has_rating_action=credit_update.get("has_rating_action", False),
    )

    print(f"     ✅ Report saved: {md_path.name}")


# ─────────────────────────────────────────────
# API Endpoints
# ─────────────────────────────────────────────

@app.get("/")
def root():
    return {"status": "ok", "message": "Bond Research AI is running 🏦"}


@app.post("/run")
async def trigger_pipeline(background_tasks: BackgroundTasks):
    """Manually trigger the full daily pipeline (used by n8n or for testing)."""
    background_tasks.add_task(run_daily_pipeline)
    return {"status": "started", "message": "Pipeline triggered in background"}


@app.post("/run/{issuer_short}")
async def trigger_single_issuer(issuer_short: str, background_tasks: BackgroundTasks):
    """Trigger pipeline for a single issuer by its short code."""
    with open("issuers.json") as f:
        issuers = json.load(f)
    issuer = next((i for i in issuers if i["short"].lower() == issuer_short.lower()), None)
    if not issuer:
        raise HTTPException(status_code=404, detail=f"Issuer '{issuer_short}' not found")
    today = date.today().isoformat()
    background_tasks.add_task(run_pipeline_for_issuer, issuer, today)
    return {"status": "started", "issuer": issuer["name"], "date": today}


@app.get("/reports")
def list_reports(run_date: Optional[str] = None):
    """List all available reports, optionally filtered by date."""
    return get_reports_index(run_date)


@app.get("/reports/{run_date}/{issuer_short}.md")
def get_markdown_report(run_date: str, issuer_short: str):
    """Return markdown report content."""
    path = REPORTS_DIR / run_date / f"{issuer_short.lower()}.md"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Report not found")
    return FileResponse(path, media_type="text/markdown")


@app.get("/reports/{run_date}/{issuer_short}.pdf")
def get_pdf_report(run_date: str, issuer_short: str):
    """Download PDF report."""
    path = REPORTS_DIR / run_date / f"{issuer_short.lower()}.pdf"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Report not found")
    return FileResponse(path, media_type="application/pdf")


@app.get("/issuers")
def list_issuers():
    """Return the configured list of issuers."""
    with open("issuers.json") as f:
        return json.load(f)


@app.get("/health")
def health():
    return {"status": "healthy"}
