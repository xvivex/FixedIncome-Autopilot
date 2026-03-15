"""
Storage Layer
SQLite database for report metadata and run history.
"""

import sqlite3
import os
from datetime import date
from pathlib import Path
from typing import List, Dict, Optional


DB_PATH = Path(os.getenv("REPORTS_DIR", "./reports")) / "metadata.db"


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they don't exist."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with _get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                issuer TEXT NOT NULL,
                run_date TEXT NOT NULL,
                md_path TEXT,
                pdf_path TEXT,
                sources_count INTEGER DEFAULT 0,
                outlook TEXT DEFAULT 'Unknown',
                has_rating_action BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(issuer, run_date)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS pipeline_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_date TEXT NOT NULL,
                issuers_processed INTEGER DEFAULT 0,
                status TEXT DEFAULT 'running',
                started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP
            )
        """)
        conn.commit()
    print(f"✅ Database initialized at {DB_PATH}")


def save_report_metadata(
    issuer: str,
    run_date: str,
    md_path: str,
    pdf_path: str,
    sources_count: int,
    outlook: str,
    has_rating_action: bool,
):
    """Insert or replace report metadata record."""
    with _get_conn() as conn:
        conn.execute("""
            INSERT OR REPLACE INTO reports
            (issuer, run_date, md_path, pdf_path, sources_count, outlook, has_rating_action)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (issuer, run_date, md_path, pdf_path, sources_count, outlook, int(has_rating_action)))
        conn.commit()


def get_reports_index(run_date: Optional[str] = None) -> List[Dict]:
    """Return list of report metadata, optionally filtered by date."""
    with _get_conn() as conn:
        if run_date:
            rows = conn.execute(
                "SELECT * FROM reports WHERE run_date = ? ORDER BY issuer",
                (run_date,)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM reports ORDER BY run_date DESC, issuer"
            ).fetchall()
    return [dict(r) for r in rows]


def get_report_by_issuer_date(issuer: str, run_date: str) -> Optional[Dict]:
    """Fetch a specific report record."""
    with _get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM reports WHERE issuer = ? AND run_date = ?",
            (issuer, run_date)
        ).fetchone()
    return dict(row) if row else None


def get_available_dates() -> List[str]:
    """Return sorted list of dates that have reports."""
    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT DISTINCT run_date FROM reports ORDER BY run_date DESC"
        ).fetchall()
    return [r["run_date"] for r in rows]
