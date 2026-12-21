"""JSON schema passed to Ollama's constrained decoding, plus Pydantic validation of the result."""
from typing import Literal

from pydantic import BaseModel, Field, model_validator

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
    score: int | None = Field(default=None, ge=1, le=5)


class LineComment(BaseModel):
    quote: str
    observation: str = ""  # what the passage says or does: checkable against the text
    effect: str = ""  # interpretation: the likely effect on a reader
    priority: Priority = "important"
    suggestion: str = ""  # replacement text built only from what the student already wrote
    question: str = ""  # asks the student for a real detail instead of inventing one
    benefit: str = ""
    drawback: str = ""

    @model_validator(mode="before")
    @classmethod
    def _legacy_comment(cls, v):
        # Older reports (and models that ignore the schema) use a single "comment" field.
        if isinstance(v, dict) and not v.get("observation") and v.get("comment"):
            v = dict(v, observation=v["comment"])
        return v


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
    """Schema for constrained decoding. Scores live inside each analysis entry (one pass, no duplicated rationale)."""
    s = ReviewReport.model_json_schema()
    props = s["properties"]
    props.pop("scores", None)
    defs = s.get("$defs", {})
    da = defs["DimensionAnalysis"]
    # Evidence lives in the quoted notes; a per-dimension quote repeated it and cost ~a third of the output tokens.
    da["properties"].pop("quote", None)
    if include_scores:
        da["properties"]["score"] = {"type": "integer", "minimum": 1, "maximum": 5}
        da["required"] = ["dimension", "assessment", "score"]
    else:
        da["properties"].pop("score", None)
        da["required"] = ["dimension", "assessment"]
    lc = defs["LineComment"]
    lc["required"] = ["quote", "observation", "effect", "priority", "suggestion", "question"]
    if not include_prompt:
        props.pop("prompt_analysis", None)
    s["required"] = ["verdict", "readiness", "strengths", "weaknesses", "analyses", "line_comments", "corrections", "recommendations"] + \
        (["prompt_analysis"] if include_prompt else [])
    return s
