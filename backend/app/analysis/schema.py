"""What a report contains (Pydantic), and the shape the model must write it in (JSON schema for constrained decoding)."""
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
    quote: str = ""  # the passage this step is about, when it answers a particular issue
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
    remembered: list[str] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def _from_model(cls, v):
        """The model writes less than the app reads: one entry per dimension keyed by name, and one list of changes in which
        each problem comes with its fix. The problem becomes an issue, the fix a step of the revision plan."""
        if not isinstance(v, dict):
            return v
        if isinstance(v.get("analyses"), dict):
            v = dict(v, analyses=[dict(a, dimension=d) for d, a in v["analyses"].items() if isinstance(a, dict)])
        if isinstance(v.get("changes"), list):
            ch = [c for c in v["changes"] if isinstance(c, dict)]
            v = dict(v, weaknesses=[{"point": c.get("problem", ""), "quote": c.get("quote", ""), "priority": c.get("priority", "important")} for c in ch],
                     recommendations=[{"action": c["fix"], "quote": c.get("quote", ""), "priority": c.get("priority", "important"), "source_ids": c.get("source_ids") or []}
                                      for c in ch if (c.get("fix") or "").strip()])
            v.pop("changes")
        return v


STR = {"type": "string"}
PRIORITY = {"type": "string", "enum": ["critical", "important", "optional"]}


def _items(low: int, high: int, **fields) -> dict:
    return {"type": "array", "minItems": low, "maxItems": high,
            "items": {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}}


# A hosted model can write both halves of a report at the same time: they are about equally long. The first holds the advice, the second the view of the
# whole draft; there the judgement by dimension comes before readiness and verdict, so that they follow from it.
HALVES = (("changes", "line_comments"),
          ("strengths", "corrections", "remembered", "prompt_analysis", "needs_verification", "analyses", "readiness", "verdict"))


def halves(schema: dict) -> list[dict]:
    out = []
    for fields in HALVES:
        props = {k: schema["properties"][k] for k in fields if k in schema["properties"]}
        out.append({"type": "object", "properties": props, "required": list(props), "additionalProperties": False})
    return out


def whole_person(mode: dict) -> bool:
    """Lenses that look at the writer, not only at the sentences."""
    return bool({"authenticity", "character", "reflection"} & set(mode["dims"]))


def ollama_schema(mode: dict, include_prompt: bool, has_sources: bool = True) -> dict:
    """The shape the model must write (constrained decoding). ReviewReport above is what the rest of the app reads.

    The order is deliberate, because a model writes left to right:
    - it copies the passage first and comments on it second, so the comment is about real words;
    - the most serious problems come first, because notes are shown to the student as they are written;
    - it works through every note before it judges readiness and writes the verdict, so the summary follows from them.
    prompts.SYSTEM_CORE lists the fields of every note in this same order: where the two differ the model hesitates, and a hosted one can get stuck there.
    Limits and required fields are part of the shape, so nothing depends on the model counting."""
    change = {"quote": STR, "problem": STR, "priority": PRIORITY, "fix": STR}
    if has_sources:
        change["source_ids"] = {"type": "array", "maxItems": 3, "items": STR}
    props: dict = {"changes": _items(1, 4, **change)}
    if mode["line_comments"][1]:
        props["line_comments"] = _items(0, mode["line_comments"][1], quote=STR, observation=STR, effect=STR, priority=PRIORITY, suggestion=STR, question=STR)
    if mode["corrections"][1]:
        props["corrections"] = _items(0, mode["corrections"][1], quote=STR, corrected=STR, explanation=STR)
    props["strengths"] = _items(1, 3, quote=STR, point=STR)
    if whole_person(mode):
        props["remembered"] = {"type": "array", "minItems": 1, "maxItems": 3, "items": STR}
    if include_prompt:
        props["prompt_analysis"] = {
            "type": "object", "required": ["central_question", "requirements", "incomplete_answer_would_miss"], "additionalProperties": False,
            "properties": {"central_question": STR,
                           "requirements": _items(1, 6, requirement=STR, evidence_quote=STR, addressed={"type": "string", "enum": ["yes", "partly", "no"]}),
                           "incomplete_answer_would_miss": STR}}
        props["needs_verification"] = {"type": "array", "maxItems": 5, "items": STR}
    props["readiness"] = {"type": "object", "required": ["explanation", "level"], "additionalProperties": False,
                          "properties": {"explanation": STR, "level": {"type": "string", "enum": ["not_ready", "needs_revision", "nearly_ready", "ready"]}}}
    props["verdict"] = STR
    one = {"assessment": STR} | ({"score": {"type": "integer", "minimum": 1, "maximum": 5}} if mode.get("scores") else {})
    props["analyses"] = {"type": "object", "required": list(mode["dims"]), "additionalProperties": False,
                         "properties": {d: {"type": "object", "properties": one, "required": list(one), "additionalProperties": False} for d in mode["dims"]}}
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}
