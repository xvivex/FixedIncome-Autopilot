# 🏦 Bond Research AI

Automated daily credit research system for Indian bond market issuers.
Built for the hackathon — runs locally, generates PDF + Markdown reports.

---

## 🚀 Quick Start (5 minutes)

### 1. Clone & configure
```bash
cd bond-research-ai
cp .env.example .env
# Edit .env and add your Anthropic API key
```

### 2. Get your Anthropic API key
Go to → https://console.anthropic.com/keys
Add it to `.env`:
```
ANTHROPIC_API_KEY=sk-ant-xxxxxxxx
```

### 3a. Run WITHOUT Docker (fastest for dev)
```bash
cd backend
pip install -r requirements.txt
python run_local.py               # runs for 2 issuers by default
python run_local.py --issuer RIL  # run for a single issuer
python run_local.py --all         # run for all 10 issuers
```

### 3b. Run WITH Docker (full stack + n8n)
```bash
docker-compose up --build
```
Then visit:
- API: http://localhost:8000
- n8n: http://localhost:5678 (admin / hackathon123)
- Trigger pipeline: POST http://localhost:8000/run

---

## 📁 Project Structure
```
bond-research-ai/
├── docker-compose.yml        # Full stack (backend + n8n)
├── .env.example              # Copy to .env and fill in keys
├── backend/
│   ├── main.py               # FastAPI server + scheduler
│   ├── issuers.json          # List of bond issuers to monitor
│   ├── run_local.py          # ⭐ Run locally without Docker
│   ├── collector/
│   │   ├── news.py           # Google News RSS scraper
│   │   ├── filings.py        # BSE India announcements API
│   │   └── ratings.py        # Credit rating news scraper
│   ├── processor/
│   │   └── extractor.py      # Clean + format collected data
│   ├── llm/
│   │   └── analyst.py        # Claude API integration
│   ├── reporter/
│   │   ├── markdown.py       # Markdown report builder
│   │   └── pdf.py            # PDF report builder
│   └── storage/
│       └── db.py             # SQLite metadata store
└── reports/                  # Generated reports (auto-created)
    └── 2026-03-11/
        ├── ril.md
        ├── ril.pdf
        └── metadata.db
```

---

## 🗂️ Adding/Editing Issuers

Edit `backend/issuers.json`. Each issuer needs:
```json
{
  "name": "Company Full Name",
  "short": "TICKER",           // used for filenames
  "bse_code": "500325",        // BSE scrip code
  "nse_symbol": "RELIANCE",
  "keywords": ["Name", "Name bond", "Name NCD"],
  "sector": "Sector description",
  "active": true               // set false to skip
}
```

---

## 🔌 n8n Workflow Setup

After `docker-compose up`, open n8n at http://localhost:5678

Import the workflow manually:
1. Click **New Workflow**
2. Add a **Cron** node → set to `0 6 * * *` (6 AM daily)
3. Add an **HTTP Request** node → POST to `http://backend:8000/run`
4. Connect and **Activate**

---

## 📊 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Health check |
| POST | `/run` | Trigger full pipeline |
| POST | `/run/{issuer_short}` | Run for one issuer |
| GET | `/reports` | List all reports |
| GET | `/reports/{date}/{slug}.md` | Get markdown report |
| GET | `/reports/{date}/{slug}.pdf` | Download PDF report |
| GET | `/issuers` | List configured issuers |

---

## 💡 Tips for the Hackathon

- **Test fast**: Use `python run_local.py --issuer RIL` to test one issuer
- **Cost**: ~$0.01–0.03 per issuer per run with Claude Sonnet
- **No data?**: If BSE API is blocked, news + ratings still work
- **PDF fails?**: WeasyPrint auto-falls back to .txt — the .md is always generated
