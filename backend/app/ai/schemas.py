"""Pydantic contracts for every structured LLM output."""
from typing import Literal

from pydantic import BaseModel, Field

Category = Literal["customers", "competitors", "market", "internal"]


class CompanyResearch(BaseModel):
    summary: str
    positioning: str = ""
    products: list[str] = Field(default_factory=list)
    customers: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)


class GenQuestion(BaseModel):
    text: str
    rationale: str = ""
    topic: str = "general"


class QuestionList(BaseModel):
    questions: list[GenQuestion]


class FollowUp(BaseModel):
    needed: bool
    question: GenQuestion | None = None


class CompetitorSuggestion(BaseModel):
    name: str
    url: str = ""
    rationale: str = ""


class CompetitorList(BaseModel):
    competitors: list[CompetitorSuggestion]


class SourceSuggestion(BaseModel):
    name: str
    url: str
    category: Category
    why_it_matters: str


class SourceList(BaseModel):
    sources: list[SourceSuggestion]


class SignalLabel(BaseModel):
    id: int
    classification: str
    impact: float = Field(ge=0, le=1)
    urgency: float = Field(ge=0, le=1)


class SignalLabels(BaseModel):
    labels: list[SignalLabel]


class SignalInterpretation(BaseModel):
    id: int
    interpretation: str


class SignalInterpretations(BaseModel):
    items: list[SignalInterpretation]


class BriefItem(BaseModel):
    text: str
    signal_ids: list[int] = Field(default_factory=list)


class BriefNarrative(BaseModel):
    summary: str
    opportunities: list[BriefItem] = Field(default_factory=list)
    risks: list[BriefItem] = Field(default_factory=list)
    recommended_actions: list[BriefItem] = Field(default_factory=list)
    watchlist: list[BriefItem] = Field(default_factory=list)
