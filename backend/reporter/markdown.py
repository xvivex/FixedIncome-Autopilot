"""
Markdown Report Builder
Generates a structured .md credit research report from LLM output.
"""

from pathlib import Path
from typing import Dict


OUTLOOK_EMOJI = {
    "Positive": "🟢",
    "Stable": "🔵",
    "Negative": "🔴",
    "Watch": "🟡",
    "Unknown": "⚪",
}

QUALITY_EMOJI = {
    "High": "🟢",
    "Medium": "🟡",
    "Low": "🔴",
}


def build_markdown_report(update: Dict, issuer: dict, run_date: str, output_path: Path):
    """
    Write a formatted markdown credit research report.
    """
    outlook = update.get("outlook", "Unknown")
    outlook_icon = OUTLOOK_EMOJI.get(outlook, "⚪")
    quality = update.get("data_quality", "Unknown")
    quality_icon = QUALITY_EMOJI.get(quality, "⚪")
    rating_badge = "⚠️ **RATING ACTION**" if update.get("has_rating_action") else ""

    md = f"""# Credit Research Update — {issuer['name']}

> **Date:** {run_date} | **Sector:** {issuer.get('sector', 'N/A')} | **Outlook:** {outlook_icon} {outlook} {rating_badge}

---

## 1. Credit Summary
{update.get('credit_summary', 'No update available.')}

---

## 2. Rating Actions
{update.get('rating_actions', 'No rating action found.')}

---

## 3. Key Developments
{update.get('key_developments', 'No material developments.')}

---

## 4. Financial Highlights
{update.get('financial_highlights', 'No financial data available.')}

---

## 5. Risk Factors
{update.get('risk_factors', 'No risk factors identified.')}

---

## 6. Outlook
**{outlook_icon} {outlook}** — {update.get('outlook_rationale', '')}

---

*Report generated automatically by Bond Research AI*
*Data Quality: {quality_icon} {quality} | BSE Code: {issuer.get('bse_code', 'N/A')} | NSE: {issuer.get('nse_symbol', 'N/A')}*
"""

    output_path.write_text(md, encoding="utf-8")
