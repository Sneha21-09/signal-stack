from datetime import datetime
from typing import Generic, Literal, TypeVar
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .crawling.urls import normalize_company_url

T = TypeVar("T")
Cat = Literal["customers", "competitors", "market", "internal"]


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


def _tz(v: str) -> str:
    try:
        ZoneInfo(v)
    except Exception as e:
        raise ValueError(f"Unknown timezone '{v}'") from e
    return v


class CompanyIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    url: str
    industry: str = Field(default="", max_length=200)
    context: str = Field(default="", max_length=5000)
    timezone: str = "UTC"

    @field_validator("url")
    @classmethod
    def _url(cls, v):
        return normalize_company_url(v)

    @field_validator("timezone")
    @classmethod
    def _t(cls, v):
        return _tz(v)


class CompanyPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    url: str | None = None
    industry: str | None = Field(default=None, max_length=200)
    context: str | None = Field(default=None, max_length=5000)
    timezone: str | None = None
    monitoring_frequency: Literal["daily", "weekly"] | None = None
    brief_weekday: int | None = Field(default=None, ge=0, le=6)
    brief_hour: int | None = Field(default=None, ge=0, le=23)

    @field_validator("url")
    @classmethod
    def _url(cls, v):
        return normalize_company_url(v) if v else v

    @field_validator("timezone")
    @classmethod
    def _t(cls, v):
        return _tz(v) if v else v


class CompanyOut(ORM):
    id: int
    name: str
    slug: str
    url: str
    industry: str
    context: str
    timezone: str
    monitoring_frequency: str
    brief_weekday: int
    brief_hour: int
    bootstrap_status: str
    bootstrap_message: str
    context_version: int
    created_at: datetime


class ProfileOut(ORM):
    summary: str
    positioning: str
    products: list
    customers: list
    keywords: list
    facts: list
    source_urls: list
    notes: str
    generated_by: str
    researched_at: datetime | None


class ProfilePatch(BaseModel):
    summary: str | None = None
    positioning: str | None = None
    products: list[str] | None = None
    customers: list[str] | None = None
    keywords: list[str] | None = None
    notes: str | None = None


class AnswerOut(ORM):
    id: int
    text: str
    updated_at: datetime


class QuestionOut(ORM):
    id: int
    position: float
    text: str
    rationale: str
    topic: str
    status: str
    is_followup: bool
    answer: AnswerOut | None


class InterviewOut(ORM):
    id: int
    version: int
    status: str
    generated_by: str
    questions: list[QuestionOut]
    current_question_id: int | None = None
    answered: int = 0
    total: int = 0


class AnswerIn(BaseModel):
    text: str = Field(min_length=1, max_length=4000)


class CompetitorIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    url: str = ""
    rationale: str = ""

    @field_validator("url")
    @classmethod
    def _u(cls, v):
        return normalize_company_url(v) if v else ""


class CompetitorPatch(BaseModel):
    status: Literal["suggested", "approved", "rejected"] | None = None
    url: str | None = None
    rationale: str | None = None


class CompetitorOut(ORM):
    id: int
    name: str
    url: str
    rationale: str
    status: str
    origin: str
    url_verified: bool


class SourceIn(BaseModel):
    category: Cat
    source_type: Literal["page", "feed"] = "page"
    name: str = Field(min_length=1, max_length=300)
    url: str
    why_it_matters: str = ""

    @field_validator("url")
    @classmethod
    def _u(cls, v):
        return normalize_company_url(v)


class SourcePatch(BaseModel):
    status: Literal["suggested", "approved", "rejected"] | None = None
    why_it_matters: str | None = None
    name: str | None = None


class SourceOut(ORM):
    id: int
    category: str
    source_type: str
    name: str
    url: str
    why_it_matters: str
    status: str
    health: str
    health_detail: str
    reliability: float
    origin: str
    robots_allowed: bool | None
    last_status_code: int | None
    last_checked: datetime | None


class EvidenceOut(ORM):
    id: int
    kind: str
    snippet: str
    url: str
    publisher: str
    published_at: datetime | None
    retrieved_at: datetime


class SignalOut(ORM):
    id: int
    category: str
    classification: str
    title: str
    fact: str
    interpretation: str
    interpretation_by: str
    url: str
    publisher: str
    published_at: datetime | None
    first_seen: datetime
    cluster_count: int
    sentiment: float | None
    source_reliability: float
    evidence_strength: float
    strategic_relevance: float
    impact: float
    urgency: float
    recency: float
    novelty: float
    rank_score: float
    status: str
    source_id: int | None


class SignalDetail(SignalOut):
    evidence: list[EvidenceOut]


class SignalPatch(BaseModel):
    status: Literal["new", "read", "dismissed"]


class DocumentOut(ORM):
    id: int
    filename: str
    mime: str
    size: int
    summary: dict
    processed: bool
    uploaded_at: datetime


class BriefListOut(ORM):
    id: int
    title: str
    period_start: datetime
    period_end: datetime
    generated_by: str
    sufficiency: dict
    created_at: datetime


class BriefOut(BriefListOut):
    content: dict
    markdown: str


class ActionOut(ORM):
    id: int
    brief_id: int | None
    title: str
    rationale: str
    priority: str
    status: str
    signal_ids: list
    created_at: datetime


class ActionPatch(BaseModel):
    status: Literal["open", "done", "dismissed"]


class JobOut(ORM):
    id: int
    job_type: str
    cron: str
    enabled: bool
    last_run: datetime | None
    last_status: str
    next_run: datetime | None = None


class JobPatch(BaseModel):
    enabled: bool


class LogOut(ORM):
    id: int
    job_type: str
    trigger: str
    status: str
    started_at: datetime
    finished_at: datetime | None
    message: str


class CrawlRunOut(ORM):
    id: int
    kind: str
    status: str
    started_at: datetime
    finished_at: datetime | None
    stats: dict
    error: str
