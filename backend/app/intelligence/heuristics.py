"""Rule-based fallbacks used when no AI provider is reachable. Output is labelled 'heuristic' wherever shown."""
import re
from collections import Counter

STOPWORDS = set("""a about above after again all also am an and any are as at be because been before being below between both but by can could did do does doing down during each few for from further had has have having he her here hers him his how i if in into is it its just me more most my no nor not now of off on once only or other our out over own same she should so some such than that the their them then there these they this those through to too under until up very was we were what when where which while who whom why will with would you your yours company companies business platform solution solutions service services new us""".split())

# (classification, regex, impact, urgency)
RULES = [
    ("regulation", r"\b(regulat\w*|law|bill|policy|compliance|ban|ruling|court|government|ministry|rbi|sebi|gdpr|tariff|visa|notification|guideline)\b", 0.75, 0.7),
    ("legal_risk", r"\b(lawsuit|sued|fine[sd]?|penalt\w+|investigation|probe|fraud|scam|violation)\b", 0.8, 0.8),
    ("outage_security", r"\b(outage|downtime|data breach|hack\w*|leak\w*|cyber\w*|vulnerabilit\w+|breach)\b", 0.8, 0.85),
    ("funding", r"\b(raises?|raised|funding|series [a-e]|seed round|investment|valuation|ipo|acquir\w+|acquisition|merger)\b", 0.7, 0.55),
    ("pricing", r"\b(pric\w+|discount|fee|fees|subscription|free tier|cost)\b", 0.6, 0.6),
    ("product_launch", r"\b(launch\w*|introduc\w+|unveil\w*|rolls? out|new feature|releases?|announce\w*|beta)\b", 0.65, 0.5),
    ("partnership", r"\b(partner\w*|collaborat\w+|tie-up|alliance|mou|integrat\w+)\b", 0.55, 0.45),
    ("expansion", r"\b(expan\w+|opens?|new (office|campus|market|centre|center)|enters?)\b", 0.6, 0.45),
    ("leadership", r"\b(appoint\w*|names? new|ceo|cto|cfo|steps down|resign\w*|hires?)\b", 0.5, 0.4),
    ("hiring", r"\b(hiring|jobs?|careers?|layoffs?|job cuts)\b", 0.4, 0.3),
    ("technology", r"\b(ai|artificial intelligence|machine learning|llm|automation|cloud|blockchain|api)\b", 0.5, 0.4),
    ("market_trend", r"\b(trend\w*|market|demand|growth|forecast|report|survey|study|outlook)\b", 0.45, 0.35),
]
NEG = ("complain", "issue", "problem", "scam", "refund", "poor", "worst", "delay", "fraud", "bad", "disappoint", "cancel", "slow", "broken", "waste", "terrible", "misleading", "unresponsive", "overpriced", "fake")
POS = {"great", "love", "helpful", "excellent", "easy", "recommend", "best", "good", "amazing", "useful", "smooth", "fast", "happy"}

CATEGORY_BASE_RELEVANCE = {"customers": 0.2, "competitors": 0.2, "market": 0.25, "internal": 0.4}

# (text, rationale, topic, context words of which any must appear; empty = always asked)
QUESTION_BANK = [
    ("Who is your ideal customer today, and what job are they hiring {company} to do?", "Anchors customer-signal monitoring on the right segment.", "customers", []),
    ("Which three companies do you lose deals or customers to most often, and why?", "Seeds competitor discovery with real market knowledge.", "competitors", []),
    ("What are the most common complaints or objections you hear from customers and prospects?", "Defines which customer sentiment to watch.", "customers", []),
    ("Which regulations, policies or industry changes could materially affect {company} in the next 12 months?", "Targets market/regulatory sources.", "market", []),
    ("What does a great quarter look like for {company}, and which metric moves first?", "Sets what 'impact' means when ranking signals.", "goals", []),
    ("Which decisions will leadership make in the next 90 days that better intelligence could improve?", "Aligns the Monday Brief with real decisions.", "decisions", []),
    ("What internal data (CRM exports, support tickets, surveys, sales reports) could we analyse for early warning signs?", "Guides the Internal signal category.", "internal", []),
    ("Which publications, communities, newsletters or people do you already trust for news about {industry}?", "Improves source recommendations.", "sources", []),
    ("What new products, features or pricing moves by others would force you to react quickly?", "Calibrates urgency for competitor signals.", "competitors", []),
    ("Which markets, regions or customer segments are you planning to enter or deprioritise?", "Focuses market monitoring geographically.", "market", []),
    ("What topics or news would be noise to you and should be ignored?", "Reduces irrelevant signals.", "noise", []),
    ("How do students, applicants or parents choose between providers like {company}, and what influences them most?", "Adapts customer monitoring to education buyers.", "customers", ["student", "university", "college", "education", "admission", "edtech", "learning"]),
    ("Which payment, compliance or trust issues most affect your customers' confidence?", "Adapts monitoring to payments and financial services.", "market", ["payment", "fintech", "bank", "lending", "finance", "insurance"]),
    ("Which clinical, privacy or reimbursement changes matter most to your users?", "Adapts monitoring to healthcare.", "market", ["health", "patient", "clinic", "medical", "pharma", "doctor"]),
    ("Which energy-policy, grid or commodity-price developments most affect your operations?", "Adapts monitoring to energy and utilities.", "market", ["energy", "power", "solar", "utility", "grid", "electric", "renewable"]),
    ("Which partners, distributors or channels are critical, and what would signal trouble there?", "Covers ecosystem risk.", "market", []),
]


def keywords_from(text: str, n: int = 15) -> list[str]:
    toks = [t for t in re.findall(r"[a-z][a-z0-9\-]{2,}", text.lower()) if t not in STOPWORDS]
    return [w for w, _ in Counter(toks).most_common(n)]


def classify(text: str) -> tuple[str, float, float]:
    low = text.lower()
    for name, rx, impact, urgency in RULES:
        if re.search(rx, low):
            return name, impact, urgency
    return "other", 0.35, 0.3


def sentiment(text: str) -> float:
    toks = re.findall(r"[a-z]+", text.lower())
    neg = sum(1 for t in toks if t.startswith(NEG))
    pos = sum(1 for t in toks if t in POS)
    return 0.0 if neg + pos == 0 else round((pos - neg) / (pos + neg), 2)


def select_questions(company: str, industry: str, context: str, n: int = 10) -> list[dict]:
    blob = f"{industry} {context} {company}".lower()
    specific, generic = [], []
    for text, why, topic, req in QUESTION_BANK:
        if req and not any(r in blob for r in req):
            continue
        q = {"text": text.format(company=company, industry=industry or "your industry"), "rationale": why, "topic": topic}
        (specific if req else generic).append(q)
    return (specific + generic)[:n]
