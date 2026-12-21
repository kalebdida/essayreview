"""JSON schema passed to Ollama's constrained decoding, plus Pydantic validation of the result."""
from typing import Literal

from pydantic import BaseModel, Field

Priority = Literal["critical", "important", "optional"]


class QuotePoint(BaseModel):
    point: str
    quote: str = ""


class Weakness(QuotePoint):
    priority: Priority = "important"
    subjective: bool = False


class DimensionAnalysis(BaseModel):
    dimension: str
    assessment: str
    quote: str = ""


class LineComment(BaseModel):
    quote: str
    comment: str
    priority: Priority = "important"
    suggestion: str = ""
    benefit: str = ""
    drawback: str = ""


class Correction(BaseModel):
    quote: str
    corrected: str
    explanation: str = ""


class Recommendation(BaseModel):
    priority: Priority = "important"
    action: str
    rationale: str = ""
    source_ids: list[str] = Field(default_factory=list)


class Score(BaseModel):
    dimension: str
    score: int = Field(ge=1, le=5)
    rationale: str


class Requirement(BaseModel):
    requirement: str
    addressed: Literal["yes", "partly", "no"]
    evidence_quote: str = ""


class PromptAnalysis(BaseModel):
    central_question: str = ""
    requirements: list[Requirement] = Field(default_factory=list)
    incomplete_answer_would_miss: str = ""


class Readiness(BaseModel):
    level: Literal["not_ready", "needs_revision", "nearly_ready", "ready"]
    explanation: str


class ReviewReport(BaseModel):
    verdict: str
    readiness: Readiness
    strengths: list[QuotePoint] = Field(default_factory=list)
    weaknesses: list[Weakness] = Field(default_factory=list)
    analyses: list[DimensionAnalysis] = Field(default_factory=list)
    line_comments: list[LineComment] = Field(default_factory=list)
    corrections: list[Correction] = Field(default_factory=list)
    recommendations: list[Recommendation] = Field(default_factory=list)
    scores: list[Score] = Field(default_factory=list)
    prompt_analysis: PromptAnalysis | None = None
    needs_verification: list[str] = Field(default_factory=list)


def ollama_schema(include_scores: bool, include_prompt: bool) -> dict:
    s = ReviewReport.model_json_schema()
    props = s["properties"]
    if not include_scores:
        props.pop("scores", None)
    if not include_prompt:
        props.pop("prompt_analysis", None)
    s["required"] = ["verdict", "readiness", "strengths", "weaknesses", "analyses", "line_comments", "corrections", "recommendations"] + \
        (["scores"] if include_scores else []) + (["prompt_analysis"] if include_prompt else [])
    return s
