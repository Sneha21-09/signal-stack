# Architecture

```
frontend (Next.js)  --/api rewrite-->  backend (FastAPI)
                                         ├─ api/            routers (companies, interview, intel, briefs+automation)
                                         ├─ ai/             provider.py (Ollama/OpenAI/Anthropic/none), schemas.py (Pydantic contracts), services.py (7 AI services)
                                         ├─ crawling/       fetcher.py (robots.txt, rate limit), extract.py, feeds.py, urls.py
                                         ├─ intelligence/   research, interview, competitors, discovery, pipeline, scoring, dedup, documents, briefs, overview, bootstrap
                                         ├─ scheduler/      APScheduler jobs: crawl, weekly_brief, monthly_audit (+ ExecutionLog)
                                         └─ models.py       17 relational tables
```

## Pipeline
`Source (approved) → Fetcher (robots.txt, ≥1.5 s per host, size/type limits) → CrawlRecord (hash, status) → candidates`
- **Feeds**: each entry is a candidate. **Pages**: only *added sentences* since the previous crawl become a candidate (first crawl = baseline).
- **Dedup**: normalised title tokens (publisher suffix removed), Jaccard ≥ 0.75 against the last 90 days. A duplicate adds evidence and raises `cluster_count` instead of creating a new signal.
- **Relevance filter**: overlap with profile/interview keywords (weak) and company/competitor names (strong); below 0.30 is dropped and counted.
- **Classification**: rule-based; an LLM may refine classification, impact and urgency for the top new signals.
- **Scores (kept separate)**: `source_reliability` (domain/publisher), `evidence_strength` (date, URL, snippet, corroboration), `strategic_relevance`; plus impact, urgency, recency (14-day half-life), novelty. `rank = (0.25 rel + 0.20 impact + 0.15 urgency + 0.15 reliability + 0.15 recency + 0.10 novelty) × (0.7 + 0.3 evidence)`.
- **Fact vs interpretation**: `Signal.fact` is a statement derived from the evidence (who published what, when, or what text was added). `Signal.interpretation` is labelled with its author (`heuristic` or `provider:model`).
- **Briefs**: items referencing signal ids that do not exist are discarded; sections with <2 signals are flagged “INSUFFICIENT DATA”.

## No-AI mode
Everything runs without a model: heuristic profile, question bank, rule-based classification, template interpretations. Competitors are then only taken from interview answers or manual entry, never guessed.
