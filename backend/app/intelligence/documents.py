"""Internal signals from uploaded CSV / Excel / PDF / TXT. Everything is computed from the file; nothing is invented."""
import csv
import io
import re
import statistics
from pathlib import Path

from sqlalchemy.orm import Session

from .. import models as m
from ..errors import AppError
from ..models import utcnow
from .dedup import dedup_key, title_tokens
from .heuristics import NEG, keywords_from
from .pipeline import INTERPRETATION, score_signal

ALLOWED = {".csv", ".xlsx", ".pdf", ".txt"}
MAX_BYTES = 10 * 1024 * 1024
RISK_RX = re.compile(r"\b(churn\w*|declin\w+|drop(ped)?|decrease\w*|loss|lost|risk\w*|delay\w*|complain\w*|cancel\w*|refund\w*|shortfall|below target|missed)\b", re.I)


def _num(v) -> float | None:
    if v is None or v == "":
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = re.sub(r"[,\s%$₹€£]", "", str(v))
    try:
        return float(s)
    except ValueError:
        return None


def summarize_table(name: str, headers: list[str], rows: list[list]) -> dict:
    cols = []
    for i, h in enumerate(headers):
        vals = [r[i] if i < len(r) else None for r in rows]
        filled = [v for v in vals if v not in (None, "")]
        nums = [n for n in (_num(v) for v in filled) if n is not None]
        col = {"name": str(h), "missing": len(vals) - len(filled)}
        if filled and len(nums) / len(filled) >= 0.8 and len(nums) >= 3:
            half = len(nums) // 2
            first, second = nums[:half], nums[half:]
            col |= {"type": "numeric", "min": min(nums), "max": max(nums), "mean": round(statistics.mean(nums), 2)}
            if len(nums) >= 10 and statistics.mean(first):
                col["trend_pct"] = round((statistics.mean(second) - statistics.mean(first)) / abs(statistics.mean(first)) * 100, 1)
        else:
            counts: dict[str, int] = {}
            for v in filled:
                counts[str(v).strip()] = counts.get(str(v).strip(), 0) + 1
            top = sorted(counts.items(), key=lambda kv: -kv[1])[:3]
            col |= {"type": "categorical", "distinct": len(counts), "top": [{"value": k, "count": c} for k, c in top]}
        cols.append(col)
    return {"sheet": name, "rows": len(rows), "columns": cols}


def parse_document(filename: str, data: bytes) -> tuple[str, dict]:
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED:
        raise AppError(f"Unsupported file type '{ext}'. Allowed: CSV, XLSX, PDF, TXT.", 415, "unsupported_media_type")
    if len(data) > MAX_BYTES:
        raise AppError("File exceeds 10 MB limit.", 413, "payload_too_large")
    if ext == ".csv":
        text = data.decode("utf-8-sig", errors="replace")
        rows = list(csv.reader(io.StringIO(text)))
        if len(rows) < 2:
            raise AppError("CSV has no data rows.", 422)
        return text[:4000], {"kind": "table", "tables": [summarize_table(filename, rows[0], rows[1:5001])]}
    if ext == ".xlsx":
        from openpyxl import load_workbook
        try:
            wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        except Exception as e:
            raise AppError(f"Could not read workbook: {e}", 422) from e
        tables = []
        for ws in wb.worksheets[:5]:
            rows = [list(r) for r in ws.iter_rows(values_only=True, max_row=5001)]
            rows = [r for r in rows if any(c not in (None, "") for c in r)]
            if len(rows) >= 2:
                tables.append(summarize_table(ws.title, [str(h or f"col{i+1}") for i, h in enumerate(rows[0])], rows[1:]))
        if not tables:
            raise AppError("Workbook has no data rows.", 422)
        return "", {"kind": "table", "tables": tables}
    if ext == ".pdf":
        from pypdf import PdfReader
        try:
            reader = PdfReader(io.BytesIO(data))
            text = "\n".join((p.extract_text() or "") for p in reader.pages[:40])
        except Exception as e:
            raise AppError(f"Could not read PDF: {e}", 422) from e
        if not text.strip():
            raise AppError("No extractable text in PDF (scanned PDFs need OCR, which is not included).", 422)
    else:
        text = data.decode("utf-8", errors="replace")
    return text[:200000], {"kind": "text", "words": len(text.split()), "keywords": keywords_from(text, 12)}


def _signal(db: Session, c: m.Company, doc: m.Document, title: str, fact: str, evidence: str, cls: str, impact: float, urgency: float) -> m.Signal:
    now = utcnow()
    s = m.Signal(company_id=c.id, category="internal", classification=cls, title=f"{doc.filename}: {title}"[:600], fact=fact, url=f"document:{doc.id}", publisher=doc.filename,
                 published_at=doc.uploaded_at, first_seen=now, dedup_key=dedup_key(f"{doc.id} {title}"), title_tokens=title_tokens(f"{doc.id} {title}"), source_reliability=0.8,
                 strategic_relevance=0.7, impact=impact, urgency=urgency, interpretation=INTERPRETATION.get(cls, ""), interpretation_by="heuristic")
    s.evidence.append(m.Evidence(kind="document", snippet=evidence[:800], url=f"document:{doc.id}", publisher=doc.filename, published_at=doc.uploaded_at))
    score_signal(s, now)
    db.add(s)
    return s


def build_signals(db: Session, c: m.Company, doc: m.Document, text: str) -> int:
    n, summary = 0, doc.summary
    if summary["kind"] == "table":
        for t in summary["tables"]:
            for col in t["columns"]:
                if n >= 6:
                    break
                tp = col.get("trend_pct")
                if col["type"] == "numeric" and tp is not None and abs(tp) >= 15:
                    word = "higher" if tp > 0 else "lower"
                    fact = f"In '{t['sheet']}', the mean of '{col['name']}' is {abs(tp)}% {word} in the second half of rows than in the first half (overall mean {col['mean']}, range {col['min']}–{col['max']}, {t['rows']} rows). Row order is assumed chronological."
                    _signal(db, c, doc, f"'{col['name']}' {'rose' if tp > 0 else 'fell'} {abs(tp)}%", fact, fact, "internal_metric", min(1, 0.4 + abs(tp) / 100), 0.5)
                    n += 1
                elif col["type"] == "categorical" and col["top"] and t["rows"] >= 10 and re.search(r"complain|reason|issue|status|churn|sentiment|category|type", col["name"], re.I):
                    top = col["top"][0]
                    share = round(top["count"] / t["rows"] * 100)
                    if share >= 40 and col["distinct"] > 1:
                        fact = f"In '{t['sheet']}', {share}% of rows have '{col['name']}' = '{top['value']}' ({top['count']} of {t['rows']})."
                        _signal(db, c, doc, f"'{top['value']}' dominates '{col['name']}' ({share}%)", fact, fact, "internal_metric", 0.5, 0.4)
                        n += 1
                if col["missing"] and t["rows"] and col["missing"] / t["rows"] > 0.3 and n < 6:
                    fact = f"Column '{col['name']}' in '{t['sheet']}' is empty in {round(col['missing']/t['rows']*100)}% of rows; analysis built on it may be unreliable."
                    _signal(db, c, doc, f"Data gap in '{col['name']}'", fact, fact, "internal_metric", 0.3, 0.3)
                    n += 1
    else:
        for sent in re.split(r"(?<=[.!?])\s+", text):
            if n >= 5:
                break
            if 30 <= len(sent) <= 400 and RISK_RX.search(sent):
                _signal(db, c, doc, sent[:90], f"Your document states: \"{sent.strip()}\"", sent.strip(), "internal_risk", 0.6, 0.5)
                n += 1
    return n


def ingest(db: Session, c: m.Company, filename: str, mime: str, data: bytes) -> m.Document:
    text, summary = parse_document(filename, data)
    doc = m.Document(company_id=c.id, filename=filename[:300], mime=mime or "", size=len(data), text_excerpt=text[:2000], summary=summary, uploaded_at=utcnow())
    db.add(doc)
    db.flush()
    summary["signals_created"] = build_signals(db, c, doc, text)
    doc.summary, doc.processed = dict(summary), True
    db.commit()
    return doc


def delete_document(db: Session, doc: m.Document):
    for s in db.query(m.Signal).filter(m.Signal.company_id == doc.company_id, m.Signal.url == f"document:{doc.id}").all():
        db.delete(s)
    db.delete(doc)
    db.commit()
