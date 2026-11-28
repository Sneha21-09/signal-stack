# PROJECT STATUS

_Last updated: 2026-11-28. Written in an offline sandbox: **the full stack has NOT been executed end-to-end.**_

## Verification reality
| Area | State |
|---|---|
| Python syntax (all backend, tests, scripts) | `compileall` passes |
| Pure-logic unit tests (`tests/backend/test_core.py`: extraction, robots rules, URL canonicalisation, dedup, scoring, heuristics) | **7/7 pass** (run via `scripts/run_pure_tests.py`; pytest/FastAPI not installable offline) |
| FastAPI app, SQLAlchemy models, Alembic, APScheduler, feedparser/httpx paths | **Written, never imported or run.** Expect small runtime fixes on first start. |
| API tests (`tests/backend/test_api.py`) | **Written, never run** (need `pip install -r backend/requirements.txt`) |
| Frontend | TypeScript **syntax** check passes; `npm install`, type-check and `next build` **not run** |
| Playwright tests | Written, not run |
| Docker / Compose | Written, not built |
| Real crawling of MeetUniversity or any site | **Not done** (sandbox has no network) |

## Requirement status
Legend: **Written** = code exists, unexecuted · **Done** = verified · **Open** = not done.

1. Tech stack: Written.
2. Premium UI (navy/off-white, responsive sidebar, charts, loading states): Written (unseen in a browser).
3. Modules 1–10 (Overview, Setup, Profile, Interview, Signal Stack, Sources, Feed, Brief, Automation, Settings): Written.
4. Intelligence engine (site research, dynamic discovery, crawl, change detection, dedup, history, evidence, classification, ranking with separate reliability/evidence/relevance, fact-vs-interpretation, robots.txt + rate limits): Written; scoring/dedup/robots/extraction **Done** (unit-tested).
5. AI engine (7 services, Pydantic-validated JSON, Ollama/OpenAI/Anthropic, graceful fallback): Written.
6. Assignment demonstration targets: **Open. NOT MET.**
   - 20 approved MeetUniversity sources, 5–10 competitors, 30 genuine records, 3 reports: need `python scripts/run_demo.py` on a networked Mac. Competitor count needs an AI provider or interview answers; without one it will be reported as not met.
   - No records or reports were fabricated; none exist yet. `docs/DEMO_RESULTS.md` is produced only by that script.
7. Database (17 models, indexes, validation, pagination, error handling): Written. **Migrations: a single baseline Alembic revision that calls `create_all`**; later changes need `alembic revision --autogenerate`.
8. Website finishing (slugs, 404/error pages, titles/descriptions, canonical, one H1, sitemap/robots/llms.txt, favicon, OG image, JSON-LD SoftwareApplication, noindex dashboards, no source maps): Written. Optimised images/bundles rely on Next defaults. Lighthouse/console-error checks **not run**.
9. Structure: Done (frontend/ backend/ docs/ scripts/ tests/ compose, Dockerfile, .env.example, README).
10. Automation: scheduler + jobs + logs + manual run Written; **“working” unproven** until run.
11. Mac setup commands: in README, untested.

## Known gaps / risks (exact)
- No authentication or multi-user isolation (single default user row).
- shadcn/ui components are hand-written in shadcn style (no CLI available offline).
- Google News / Bing / Reddit RSS may be blocked by their robots.txt or rate limits; those sources will show `blocked`/`failed`, which lowers the achievable source/record counts.
- Scanned PDFs: no OCR.
- Scheduler is in-process: run one uvicorn worker.
- `monitoring_frequency` drives the `crawl` job; `brief_weekday/hour` drive the brief and audit jobs.

## Exact next steps
1. `./scripts/setup_mac.sh`, fix any import/runtime errors, run `cd backend && pytest` until green.
2. `cd frontend && npm run typecheck && npm run build`; fix type errors.
3. Start Ollama (`ollama pull llama3.1:8b`) and the app; run `python scripts/run_demo.py`; read `docs/DEMO_RESULTS.md`.
4. If targets are unmet, approve more sources / answer the interview / add competitors manually and re-crawl; do not pad.
5. `npm run test:e2e`; `docker compose up --build`.
