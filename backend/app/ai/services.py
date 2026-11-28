"""Reusable AI services. Each returns validated Pydantic data or None (caller then uses heuristics).
Prompts instruct the model to never invent facts; interpretations are always stored separately from facts."""
import json

from .provider import LLM
from .schemas import (BriefNarrative, CompanyResearch, CompetitorList, FollowUp, QuestionList, SignalInterpretations, SignalLabels, SourceList)

SYS = ("You are a careful competitive-intelligence analyst. Use ONLY the provided material. Never invent companies, URLs, dates, figures or quotes. "
       "If unsure, omit. Keep strategic interpretation clearly separate from facts.")


def research_company(llm: LLM, ctx: dict, pages: list[dict]) -> CompanyResearch | None:
    material = "\n\n".join(f"URL: {p['url']}\nTitle: {p['title']}\nText: {p['text'][:2500]}" for p in pages[:6])
    return llm.json(SYS, f"Company: {ctx['name']} ({ctx['url']}), industry: {ctx['industry']}\nUser context: {ctx['context']}\n\nCrawled pages:\n{material}\n\n"
                    "Summarise what the company does, its positioning, products/services, target customers and 10 monitoring keywords, based only on the pages.", CompanyResearch)


def generate_questions(llm: LLM, ctx: dict, answered: list[tuple[str, str]], n: int = 10) -> QuestionList | None:
    prior = "\n".join(f"Q: {q}\nA: {a}" for q, a in answered) or "(none yet)"
    return llm.json(SYS, f"Company: {ctx['name']}, industry: {ctx['industry']}\nContext: {ctx['context']}\nProfile: {ctx.get('summary','')}\nPrevious Q&A:\n{prior}\n\n"
                    f"Write exactly {n} adaptive interview questions specific to this company, covering customers, competitors, market, internal data, goals and decisions. "
                    "Do not repeat or rephrase previous questions. One question each; no compound questions.", QuestionList)


def followup(llm: LLM, ctx: dict, question: str, answer: str, asked: list[str]) -> FollowUp | None:
    return llm.json(SYS, f"Company: {ctx['name']}\nQuestion: {question}\nAnswer: {answer}\nAlready asked: {json.dumps(asked)}\n\n"
                    "If the answer is vague or opens an important thread, return needed=true with ONE short follow-up that is not already asked; otherwise needed=false.", FollowUp)


def suggest_competitors(llm: LLM, ctx: dict, known: list[str], interview: str) -> CompetitorList | None:
    return llm.json(SYS, f"Company: {ctx['name']} ({ctx['url']}), industry: {ctx['industry']}\nContext: {ctx['context']}\nProfile: {ctx.get('summary','')}\nInterview notes:\n{interview}\nAlready known: {known}\n\n"
                    "Suggest 5 to 10 REAL direct and adjacent competitors you are confident exist, with their official homepage URL if certain (else empty) and a one-sentence rationale. Do not include the company itself.", CompetitorList)


def recommend_sources(llm: LLM, ctx: dict, competitors: list[str]) -> SourceList | None:
    return llm.json(SYS, f"Company: {ctx['name']}, industry: {ctx['industry']}, context: {ctx['context']}\nCompetitors: {competitors}\n\n"
                    "Recommend up to 10 authoritative public sources with a working RSS/Atom feed or news page URL you are confident exists (regulators, industry bodies, trade press). "
                    "category must be customers, competitors, market or internal. Explain why each matters in one sentence. Only well-known URLs.", SourceList)


def label_signals(llm: LLM, ctx: dict, items: list[dict]) -> SignalLabels | None:
    return llm.json(SYS, f"Company: {ctx['name']} ({ctx['industry']}). Classify each item with classification (one of product_launch, pricing, funding, partnership, hiring, regulation, customer_complaint, customer_praise, market_trend, technology, leadership, expansion, legal_risk, outage_security, other), "
                    f"impact (0-1 potential business impact for this company) and urgency (0-1).\nItems:\n{json.dumps(items)}", SignalLabels)


def interpret_signals(llm: LLM, ctx: dict, items: list[dict]) -> SignalInterpretations | None:
    return llm.json(SYS, f"Company: {ctx['name']}; profile: {ctx.get('summary','')}\nFor each item write ONE or TWO sentences on the strategic implication for this company. "
                    f"Phrase as interpretation ('This may...', 'Suggests...'), never as fact.\nItems:\n{json.dumps(items)}", SignalInterpretations)


def write_brief(llm: LLM, ctx: dict, items: list[dict]) -> BriefNarrative | None:
    return llm.json(SYS, f"Write the Monday executive brief narrative for {ctx['name']} using ONLY these signals (reference them by id in signal_ids; never reference other ids).\n{json.dumps(items)}\n\n"
                    "summary: 3-4 sentences. opportunities, risks, recommended_actions (concrete, owner-agnostic), watchlist: each with text and signal_ids. Empty lists if the evidence is thin.", BriefNarrative)
