# ChatScope AI — Intelligent WhatsApp Chat Analyzer

ChatScope AI is a full-stack, privacy-first WhatsApp conversation analytics platform built with **React + TypeScript + Tailwind CSS + Recharts** and **FastAPI + SQLAlchemy + PostgreSQL**.

## Key Features
- **Flexible WhatsApp TXT Parser**: Supports UTF-8 & UTF-16 encodings, Android & iOS formats, 12h/24h timestamps, automatic DMY/MDY/YMD disambiguation, multiline messages, emojis, Sinhala/Singlish/Tamil/Unicode characters, media placeholders, system notifications, and low-confidence preview confirmation.
- **Quantitative Analytics Engine**: General metrics, participant comparisons, communication leaderboards, hourly/daily/weekly 7×24 heatmap, monthly/yearly activity, weekday vs weekend splits, 14-category multi-label rule classification, and configurable cross-participant response-time latency (`30m` / `1h` / `24h`).
- **Local-First NLP & Optional AI Insights**: VADER sentiment baseline, 8-category emotion signals, NLTK stopword-filtered word/n-gram/emoji analysis, dark-themed WordClouds (overall & per participant), local TF-IDF topic extraction, and optional user-consented OpenAI/Gemini summarization with strict data minimization.
- **Interactive SaaS Dashboard**: Dark-first glassmorphic UI across 15 pages with 10 interactive charts, participant/date/category cross-filters, and PNG chart exports.
- **Downloadable Reports**: Multi-section ReportLab PDF reports (with section picker & embedded charts), UTF-8-BOM CSV exports (`pandas`), and styled 5-sheet Excel `.xlsx` workbooks (`openpyxl`).
- **Security & Privacy Controls**: bcrypt password hashing, JWT authentication, per-user data isolation, sliding-window rate limiting, defensive security headers, automatic temporary file cleanup, and one-click conversation/account deletion.

---

## Project Structure

```text
whatsappchatanalyzer/
├── frontend/          # React 18 + Vite + TypeScript + Tailwind CSS + Recharts + Playwright
├── backend/           # FastAPI + SQLAlchemy 2.0 + Alembic + Parser/Analytics/NLP/Reports
├── sample-data/       # Synthetic WhatsApp chat export fixtures
├── docs/              # ARCHITECTURE.md, DEPLOYMENT.md, DEVELOPMENT_PROGRESS.md
├── docker-compose.yml # PostgreSQL 16 + Backend + Nginx Frontend
├── .env.example       # Environment variable template
└── README.md
```

---

## Quick Start (Docker Compose)

```bash
cp .env.example .env
docker compose up -d --build
```
- Web App: `http://localhost:5173`
- API Health: `http://localhost:8000/api/health`
- Swagger Docs: `http://localhost:8000/docs`

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for production hardening and database backups.

---

## Local Development Setup

### Prerequisites
- **Python 3.12+**
- **Node.js 20+** and **npm 10+**
- **PostgreSQL 16** (or local SQLite fallback via `DATABASE_URL=sqlite:///./chatscope_dev.db`)

### 1. Environment Configuration

**Windows PowerShell:**
```powershell
Copy-Item .env.example .env
```

**Linux / macOS:**
```bash
cp .env.example .env
```

### 2. Backend Setup

**Windows PowerShell:**
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

**Linux / macOS:**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend Setup

**Windows PowerShell & Linux / macOS:**
```bash
cd frontend
npm install
npm run dev
```

---

## Testing Commands

**Backend (`pytest`):**
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

**Frontend Unit & Build (`vitest`, `eslint`, `vite build`):**
```powershell
cd frontend
npm run test
npm run lint
npm run build
```

**End-to-End (`playwright` — requires backend on `:8000` & frontend on `:5173`):**
```powershell
cd frontend
npx playwright install chromium
npm run test:e2e
```

---

## Methodology & Limitations
- **Automated Sentiment**: VADER is calibrated for English text; sentiment on Sinhala, Singlish, Tamil, or sarcastic messages is approximate and should not be interpreted as psychological diagnosis.
- **Reply Latency**: Measures elapsed time between consecutive timestamped messages from different participants within the configured active window (`30m` / `1h` / `24h`), not actual reading or typing duration.
- **Media & Voice**: Only exported `.txt` placeholders (e.g., `<Media omitted>`) are counted; raw audio, image, or video media are not analyzed.
