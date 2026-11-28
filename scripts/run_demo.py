"""Runs the three-company demonstration against the REAL network and writes docs/DEMO_RESULTS.md.

    cd backend && python ../scripts/run_demo.py [--approve-top 22] [--companies ../scripts/demo_companies.json]

Per company: create -> research -> interview -> competitors -> source discovery -> approve sources -> crawl -> brief.
Approval is normally a human decision; --approve-top auto-approves the N most reliable suggested sources so the demo can run unattended.
Targets are REPORTED AS MET OR NOT MET from database counts. Nothing is invented or padded.
"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from sqlalchemy import func, select  # noqa: E402

from app import models as m  # noqa: E402
from app.ai.provider import get_llm  # noqa: E402
from app.crawling.urls import normalize_company_url, slugify  # noqa: E402
from app.db import SessionLocal, init_db  # noqa: E402
from app.intelligence.bootstrap import bootstrap_company  # noqa: E402
from app.intelligence.briefs import generate_brief  # noqa: E402
from app.intelligence.pipeline import run_crawl  # noqa: E402
from app.scheduler import manager  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--approve-top", type=int, default=22)
    ap.add_argument("--companies", default=str(Path(__file__).with_name("demo_companies.json")))
    args = ap.parse_args()
    init_db()
    db = SessionLocal()
    llm = get_llm()
    print("AI:", llm.status())
    rows = []
    for spec in json.loads(Path(args.companies).read_text()):
        c = db.scalar(select(m.Company).where(m.Company.slug == slugify(spec["name"])))
        if not c:
            c = m.Company(slug=slugify(spec["name"]), **{**spec, "url": normalize_company_url(spec["url"])})
            db.add(c)
            db.commit()
            manager.sync_company(db, c)
        print(f"\n== {c.name}: bootstrap")
        bootstrap_company(db, c.id)
        db.refresh(c)
        print("  ", c.bootstrap_status, c.bootstrap_message)
        pending = sorted([s for s in c.sources if s.status == "suggested"], key=lambda s: -s.reliability)
        for s in pending[: args.approve_top]:
            s.status = "approved"
        for comp in c.competitors:
            if comp.status == "suggested":
                comp.status = "approved"
        db.commit()
        print("== crawl")
        run = run_crawl(db, c, "manual")
        print("  ", run.status, run.stats)
        brief = generate_brief(db, c)
        n = lambda model, *w: db.scalar(select(func.count()).select_from(model).where(model.company_id == c.id, *w)) or 0
        rows.append({"name": c.name, "approved_sources": n(m.Source, m.Source.status == "approved"), "competitors": n(m.Competitor, m.Competitor.status == "approved"), "signals": n(m.Signal),
                     "unhealthy": n(m.Source, m.Source.status == "approved", m.Source.health.in_(["failed", "blocked"])), "brief_id": brief.id, "brief_by": brief.generated_by,
                     "insufficient": brief.content["data_notes"], "crawl": run.stats, "note": c.bootstrap_message})
    total = sum(r["signals"] for r in rows)
    mu = rows[0]
    lines = [f"# Demo results ({datetime.utcnow():%Y-%m-%d %H:%M} UTC)", "", f"AI mode: **{llm.status()['mode']}** ({llm.label})", "",
             "| Target | Result | Met |", "|---|---|---|",
             f"| 20 approved {mu['name']} sources | {mu['approved_sources']} | {'yes' if mu['approved_sources'] >= 20 else 'NO'} |",
             f"| 5-10 competitors ({mu['name']}) | {mu['competitors']} | {'yes' if 5 <= mu['competitors'] <= 10 else 'NO'} |",
             f"| 30 intelligence records (all companies) | {total} | {'yes' if total >= 30 else 'NO'} |",
             f"| 3 company reports | {len(rows)} | {'yes' if len(rows) == 3 else 'NO'} |", ""]
    for r in rows:
        lines += [f"## {r['name']}", f"- Approved sources: {r['approved_sources']} (unhealthy: {r['unhealthy']}); competitors: {r['competitors']}; signals: {r['signals']}; brief #{r['brief_id']} ({r['brief_by']})",
                  f"- Crawl stats: `{r['crawl']}`", f"- Setup notes: {r['note'] or 'none'}"] + [f"- Data note: {x}" for x in r["insufficient"]] + [""]
    out = Path(__file__).resolve().parents[1] / "docs" / "DEMO_RESULTS.md"
    out.write_text("\n".join(lines))
    print("\n".join(lines))
    print(f"\nWritten to {out}")


if __name__ == "__main__":
    main()
