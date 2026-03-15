"""
LLM Analyst
Uses Groq (free) to generate structured credit research updates.
Models available: llama-3.3-70b-versatile, mixtral-8x7b-32768, gemma2-9b-it
"""

import json
import os
from groq import Groq
from typing import Dict


client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# Best free model for structured financial analysis
MODEL = "llama-3.3-70b-versatile"

SYSTEM_PROMPT = """You are a senior credit analyst specializing in Indian bond markets and fixed income securities.
You produce concise, factual, and well-structured credit research updates for institutional investors.
Your analysis is grounded in data — you do not speculate beyond what the sources support.
When information is unavailable, you clearly state "No update available."
Always respond in the exact JSON format requested. Never include markdown fences or extra text."""


CREDIT_UPDATE_PROMPT = """Issuer: {issuer_name}
Sector: {sector}
Analysis Date: {run_date}

Below is the latest information collected from news, corporate filings, and rating agency sources
in the past 24-72 hours:

---
{context}
---

Based on this information, generate a credit research update as a JSON object with these exact keys:

{{
  "issuer": "{issuer_name}",
  "date": "{run_date}",
  "credit_summary": "2-3 sentence overall credit assessment",
  "rating_actions": "Any new ratings, upgrades, downgrades, outlook changes from CRISIL/ICRA/CARE/Moody's/Fitch. State 'No rating action found' if none.",
  "key_developments": "2-4 bullet points of material events (fundraising, debt issuance, M&A, defaults, regulatory actions)",
  "financial_highlights": "Key financial metrics mentioned (revenue, EBITDA, leverage, interest coverage). State 'No financial data available' if absent.",
  "risk_factors": "2-3 key credit risks to monitor",
  "outlook": "One of: Positive | Stable | Negative | Watch | Unknown",
  "outlook_rationale": "One sentence explaining the outlook",
  "has_rating_action": true or false,
  "data_quality": "One of: High | Medium | Low — based on how much relevant data was available"
}}

Respond ONLY with the JSON object. No preamble, no markdown fences, no extra text."""


async def generate_credit_update(issuer: dict, context: str, run_date: str) -> Dict:
    """
    Call Groq LLM to generate a structured credit research update for an issuer.
    Returns a parsed dict with the credit update fields.
    """
    prompt = CREDIT_UPDATE_PROMPT.format(
        issuer_name=issuer["name"],
        sector=issuer.get("sector", "Unknown"),
        run_date=run_date,
        context=context,
    )

    try:
        response = client.chat.completions.create(
            model=MODEL,
            max_tokens=1500,
            temperature=0.1,  # low temperature for factual financial output
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
        )

        raw = response.choices[0].message.content.strip()

        # Strip markdown fences if model included them anyway
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        raw = raw.strip()

        result = json.loads(raw)
        print(f"     🤖 LLM done for {issuer['name']} | Outlook: {result.get('outlook')} | Quality: {result.get('data_quality')}")
        return result

    except json.JSONDecodeError as e:
        print(f"     ❌ JSON parse error for {issuer['name']}: {e}\nRaw: {raw[:200]}")
        return _fallback_update(issuer, run_date)
    except Exception as e:
        print(f"     ❌ Groq API error for {issuer['name']}: {e}")
        return _fallback_update(issuer, run_date)


def _fallback_update(issuer: dict, run_date: str) -> Dict:
    """Return a safe empty update if LLM call fails."""
    return {
        "issuer": issuer["name"],
        "date": run_date,
        "credit_summary": "Analysis unavailable due to a processing error.",
        "rating_actions": "No update available.",
        "key_developments": "No update available.",
        "financial_highlights": "No financial data available.",
        "risk_factors": "Unable to assess.",
        "outlook": "Unknown",
        "outlook_rationale": "Insufficient data.",
        "has_rating_action": False,
        "data_quality": "Low",
    }