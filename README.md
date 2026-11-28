# SIGNAL STACK

*Intelligence that drives decisions.*

Company intelligence and executive-briefing SaaS: research a company's public website, discover public sources, crawl them politely, detect new and changed content, deduplicate, score, and generate an evidence-backed **Monday Brief**.

**Read [`PROJECT_STATUS.md`](PROJECT_STATUS.md) first.** It states exactly what has and has not been verified.

## Stack
Next.js 14 · TypeScript · Tailwind · shadcn/ui-style components · Recharts | FastAPI · Pydantic v2 · SQLAlchemy 2 · Alembic | PostgreSQL (SQLite fallback) | httpx · BeautifulSoup · feedparser | APScheduler | Ollama / OpenAI-compatible / Anthropic (all optional) | pytest · Playwright | Docker Compose

## Mac setup (local, SQLite)
```bash
cd signal-stack
./scripts/setup_mac.sh          # venv, pip, alembic upgrade, npm install, creates .env
# optional local AI (without it the app runs in clearly-labelled heuristic mode):
brew install ollama && (ollama serve &) && ollama pull llama3.1:8b
./scripts/start.sh              # API http://localhost:8000/docs  ·  UI http://localhost:3000
```
Manual alternative:
```bash
cd backend && python3.12 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
alembic upgrade head && uvicorn app.main:app --port 8000
cd ../frontend && npm install && BACKEND_URL=http://localhost:8000 npm run dev
```

## Docker (PostgreSQL)
```bash
cp .env.example .env
docker compose up --build                 # UI :3000, API :8000, Postgres
docker compose --profile ollama up --build   # also runs Ollama (then: docker compose exec ollama ollama pull llama3.1:8b)
```

## Using it
1. **Company Setup**: name, URL, industry, context. Research, interview, competitors and source suggestions run in the background.
2. **Source Manager**: approve sources (only approved ones are crawled). **Signal Stack → Run crawl**.
3. **AI Interview**: answer one question at a time; follow-ups appear automatically.
4. **Intelligence Feed / Signal Stack**: ranked signals with evidence. **Monday Brief → Generate**.
5. **Automation**: weekly brief, monthly source audit, run-now buttons and logs.

## The three-company demonstration
```bash
cd backend && source .venv/bin/activate
python ../scripts/run_demo.py            # real network; writes docs/DEMO_RESULTS.md with met / NOT met per target
```
Targets (20 approved sources, 5–10 competitors, 30 records, 3 reports) are **reported from database counts**. Competitor discovery needs an AI provider (or your interview answers / manual entry); without one the report will say the target is not met.

## Tests
```bash
cd backend && pytest                      # unit + API tests (network faked)
cd frontend && npx playwright install chromium && npm run test:e2e   # needs backend running with SCHEDULER_ENABLED=false
```

## Configuration
See `.env.example`. `AI_PROVIDER=ollama|openai|anthropic|none`. Keys are read from the environment only and never returned by any endpoint.

## Honest limits
- No authentication (single local user).
- Google News/Bing/Reddit RSS endpoints are used as discovery feeds; they are fetched only if their robots.txt permits and may rate-limit or block. Blocked sources are shown as such, not hidden.
- Website Terms of Service cannot be machine-checked: sources require human approval.
- Scanned PDFs need OCR (not included).
- Run a single backend worker (the scheduler is in-process).
