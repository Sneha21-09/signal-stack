from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def utcnow() -> datetime:
    """Naive UTC timestamps everywhere (SQLite-safe)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _fk(table: str, null=False, ondelete="CASCADE"):
    return mapped_column(ForeignKey(f"{table}.id", ondelete=ondelete), nullable=null, index=True)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    name: Mapped[str] = mapped_column(String(120), default="Local user")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    companies = relationship("Company", back_populates="user")


class Company(Base):
    __tablename__ = "companies"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = _fk("users", null=True, ondelete="SET NULL")
    name: Mapped[str] = mapped_column(String(200))
    slug: Mapped[str] = mapped_column(String(220), unique=True)
    url: Mapped[str] = mapped_column(String(500))
    industry: Mapped[str] = mapped_column(String(200), default="")
    context: Mapped[str] = mapped_column(Text, default="")
    timezone: Mapped[str] = mapped_column(String(64), default="UTC")
    monitoring_frequency: Mapped[str] = mapped_column(String(16), default="weekly")  # daily | weekly
    brief_weekday: Mapped[int] = mapped_column(Integer, default=0)  # 0 = Monday
    brief_hour: Mapped[int] = mapped_column(Integer, default=8)
    bootstrap_status: Mapped[str] = mapped_column(String(16), default="idle")  # idle|running|done|error
    bootstrap_message: Mapped[str] = mapped_column(Text, default="")
    context_version: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="companies")
    profile = relationship("CompanyProfile", uselist=False, cascade="all, delete-orphan")
    interviews = relationship("Interview", cascade="all, delete-orphan")
    competitors = relationship("Competitor", cascade="all, delete-orphan")
    sources = relationship("Source", cascade="all, delete-orphan")
    crawl_runs = relationship("CrawlRun", cascade="all, delete-orphan")
    signals = relationship("Signal", cascade="all, delete-orphan")
    briefs = relationship("Brief", cascade="all, delete-orphan")
    actions = relationship("Action", cascade="all, delete-orphan")
    documents = relationship("Document", cascade="all, delete-orphan")
    jobs = relationship("ScheduledJob", cascade="all, delete-orphan")
    logs = relationship("ExecutionLog", cascade="all, delete-orphan")


class CompanyProfile(Base):
    __tablename__ = "company_profiles"
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"), unique=True)
    summary: Mapped[str] = mapped_column(Text, default="")
    positioning: Mapped[str] = mapped_column(Text, default="")
    products: Mapped[list] = mapped_column(JSON, default=list)
    customers: Mapped[list] = mapped_column(JSON, default=list)
    keywords: Mapped[list] = mapped_column(JSON, default=list)
    facts: Mapped[list] = mapped_column(JSON, default=list)  # [{text,url}] verified from crawled pages
    source_urls: Mapped[list] = mapped_column(JSON, default=list)
    notes: Mapped[str] = mapped_column(Text, default="")  # user-maintained
    generated_by: Mapped[str] = mapped_column(String(64), default="")
    researched_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class Interview(Base):
    __tablename__ = "interviews"
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = _fk("companies")
    version: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(16), default="active")  # active | complete | archived
    generated_by: Mapped[str] = mapped_column(String(64), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    questions = relationship("Question", cascade="all, delete-orphan", order_by="Question.position")


class Question(Base):
    __tablename__ = "questions"
    id: Mapped[int] = mapped_column(primary_key=True)
    interview_id: Mapped[int] = _fk("interviews")
    parent_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    position: Mapped[float] = mapped_column(Float, default=0)  # follow-ups sit right after their parent
    text: Mapped[str] = mapped_column(Text)
    rationale: Mapped[str] = mapped_column(Text, default="")
    topic: Mapped[str] = mapped_column(String(64), default="general")
    status: Mapped[str] = mapped_column(String(12), default="pending")  # pending|answered|skipped
    is_followup: Mapped[bool] = mapped_column(Boolean, default=False)
    answer = relationship("Answer", uselist=False, cascade="all, delete-orphan")


class Answer(Base):
    __tablename__ = "answers"
    id: Mapped[int] = mapped_column(primary_key=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"), unique=True)
    text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class Competitor(Base):
    __tablename__ = "competitors"
    __table_args__ = (UniqueConstraint("company_id", "name"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = _fk("companies")
    name: Mapped[str] = mapped_column(String(200))
    url: Mapped[str] = mapped_column(String(500), default="")
    rationale: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(12), default="suggested")  # suggested|approved|rejected
    origin: Mapped[str] = mapped_column(String(16), default="ai")  # ai | interview | manual
    url_verified: Mapped[bool] = mapped_column(Boolean, default=False)  # homepage actually reachable
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Source(Base):
    __tablename__ = "sources"
    __table_args__ = (UniqueConstraint("company_id", "url"), Index("ix_sources_company_status", "company_id", "status"))
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = _fk("companies")
    category: Mapped[str] = mapped_column(String(16))  # customers|competitors|market|internal
    source_type: Mapped[str] = mapped_column(String(16))  # page|feed|news_query|reddit_query
    name: Mapped[str] = mapped_column(String(300))
    url: Mapped[str] = mapped_column(String(1000))
    why_it_matters: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(12), default="suggested")  # suggested|approved|rejected
    health: Mapped[str] = mapped_column(String(12), default="unknown")  # unknown|ok|degraded|failed|blocked
    health_detail: Mapped[str] = mapped_column(Text, default="")
    reliability: Mapped[float] = mapped_column(Float, default=0.5)
    origin: Mapped[str] = mapped_column(String(16), default="heuristic")  # company_site|heuristic|ai|manual
    robots_allowed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    last_status_code: Mapped[int | None] = mapped_column(Integer, nullable=True)
    last_checked: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class CrawlRun(Base):
    __tablename__ = "crawl_runs"
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = _fk("companies")
    kind: Mapped[str] = mapped_column(String(16), default="manual")  # manual|scheduled|audit
    status: Mapped[str] = mapped_column(String(12), default="running")  # running|done|error
    started_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    stats: Mapped[dict] = mapped_column(JSON, default=dict)
    error: Mapped[str] = mapped_column(Text, default="")
    records = relationship("CrawlRecord", cascade="all, delete-orphan")


class CrawlRecord(Base):
    __tablename__ = "crawl_records"
    __table_args__ = (Index("ix_crawl_records_source_time", "source_id", "fetched_at"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = _fk("crawl_runs")
    source_id: Mapped[int | None] = _fk("sources", null=True, ondelete="SET NULL")
    url: Mapped[str] = mapped_column(String(1000))
    fetched_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    status_code: Mapped[int | None] = mapped_column(Integer, nullable=True)
    content_hash: Mapped[str] = mapped_column(String(64), default="")
    changed: Mapped[bool] = mapped_column(Boolean, default=False)
    item_count: Mapped[int] = mapped_column(Integer, default=0)
    new_signals: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str] = mapped_column(Text, default="")
    content_text: Mapped[str] = mapped_column(Text, default="")  # capped; used for change diffs


class Signal(Base):
    __tablename__ = "signals"
    __table_args__ = (
        Index("ix_signals_company_rank", "company_id", "rank_score"),
        Index("ix_signals_company_cat", "company_id", "category"),
        Index("ix_signals_dedup", "company_id", "dedup_key"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = _fk("companies")
    source_id: Mapped[int | None] = _fk("sources", null=True, ondelete="SET NULL")
    category: Mapped[str] = mapped_column(String(16))
    classification: Mapped[str] = mapped_column(String(32), default="other")
    title: Mapped[str] = mapped_column(String(600))
    fact: Mapped[str] = mapped_column(Text, default="")  # verifiable statement taken from the evidence
    interpretation: Mapped[str] = mapped_column(Text, default="")  # strategic reading (AI or heuristic)
    interpretation_by: Mapped[str] = mapped_column(String(64), default="")
    url: Mapped[str] = mapped_column(String(1000), default="")
    publisher: Mapped[str] = mapped_column(String(300), default="")
    published_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    first_seen: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    dedup_key: Mapped[str] = mapped_column(String(64))
    title_tokens: Mapped[list] = mapped_column(JSON, default=list)
    cluster_count: Mapped[int] = mapped_column(Integer, default=1)
    sentiment: Mapped[float | None] = mapped_column(Float, nullable=True)
    source_reliability: Mapped[float] = mapped_column(Float, default=0.5)
    evidence_strength: Mapped[float] = mapped_column(Float, default=0.5)
    strategic_relevance: Mapped[float] = mapped_column(Float, default=0.5)
    impact: Mapped[float] = mapped_column(Float, default=0.5)
    urgency: Mapped[float] = mapped_column(Float, default=0.5)
    recency: Mapped[float] = mapped_column(Float, default=0.5)
    novelty: Mapped[float] = mapped_column(Float, default=1.0)
    rank_score: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(12), default="new")  # new|read|dismissed
    evidence = relationship("Evidence", cascade="all, delete-orphan", order_by="Evidence.id")


class Evidence(Base):
    __tablename__ = "evidence"
    id: Mapped[int] = mapped_column(primary_key=True)
    signal_id: Mapped[int] = _fk("signals")
    kind: Mapped[str] = mapped_column(String(16), default="web")  # web | document
    snippet: Mapped[str] = mapped_column(Text)
    url: Mapped[str] = mapped_column(String(1000), default="")
    publisher: Mapped[str] = mapped_column(String(300), default="")
    published_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Brief(Base):
    __tablename__ = "briefs"
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = _fk("companies")
    title: Mapped[str] = mapped_column(String(300))
    period_start: Mapped[datetime] = mapped_column(DateTime)
    period_end: Mapped[datetime] = mapped_column(DateTime)
    content: Mapped[dict] = mapped_column(JSON, default=dict)
    markdown: Mapped[str] = mapped_column(Text, default="")
    generated_by: Mapped[str] = mapped_column(String(64), default="")
    sufficiency: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Action(Base):
    __tablename__ = "actions"
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = _fk("companies")
    brief_id: Mapped[int | None] = _fk("briefs", null=True, ondelete="SET NULL")
    title: Mapped[str] = mapped_column(String(500))
    rationale: Mapped[str] = mapped_column(Text, default="")
    priority: Mapped[str] = mapped_column(String(8), default="medium")
    signal_ids: Mapped[list] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(12), default="open")  # open|done|dismissed
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Document(Base):
    __tablename__ = "documents"
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = _fk("companies")
    filename: Mapped[str] = mapped_column(String(300))
    mime: Mapped[str] = mapped_column(String(100), default="")
    size: Mapped[int] = mapped_column(Integer, default=0)
    text_excerpt: Mapped[str] = mapped_column(Text, default="")
    summary: Mapped[dict] = mapped_column(JSON, default=dict)
    processed: Mapped[bool] = mapped_column(Boolean, default=False)
    error: Mapped[str] = mapped_column(Text, default="")
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class ScheduledJob(Base):
    __tablename__ = "scheduled_jobs"
    __table_args__ = (UniqueConstraint("company_id", "job_type"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = _fk("companies")
    job_type: Mapped[str] = mapped_column(String(24))  # weekly_brief | monthly_audit
    cron: Mapped[str] = mapped_column(String(64))  # "minute hour day month day_of_week"
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    last_run: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_status: Mapped[str] = mapped_column(String(12), default="never")


class ExecutionLog(Base):
    __tablename__ = "execution_logs"
    __table_args__ = (Index("ix_logs_company_time", "company_id", "started_at"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = _fk("companies")
    job_id: Mapped[int | None] = _fk("scheduled_jobs", null=True, ondelete="SET NULL")
    job_type: Mapped[str] = mapped_column(String(24))
    trigger: Mapped[str] = mapped_column(String(12), default="manual")  # scheduled|manual
    status: Mapped[str] = mapped_column(String(12), default="running")
    started_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    message: Mapped[str] = mapped_column(Text, default="")
