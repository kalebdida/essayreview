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
    question: str = ""  # taken over from a line comment on the same passage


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
    kind: Literal["", "ask", "tighten"] = ""  # the job it comes from, when a report was written in parts
    suggestion: str = ""  # replacement text built only from what the student already wrote
    question: str = ""  # asks the student for a real detail instead of inventing one
    already: str = ""  # words of the essay that answer the question; only looked at to decide whether the note is kept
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


# A hosted model can write the parts of a report at the same time, each about equally long. Every part is one job: the main advice, sentences where only the
# student knows what is missing, sentences with too many words, what works and what is an error, and the view of the whole draft. In the last one the judgement
# by dimension comes before readiness and verdict, so that they follow from it.
PARTS = {"changes": ("changes",), "line_comments": ("line_comments",), "ask": ("line_comments",), "tighten": ("line_comments",),
         "keep": ("strengths", "corrections", "remembered", "needs_verification"), "judge": ("prompt_analysis", "analyses", "readiness", "verdict")}
FROM_LIBRARY = ("changes", "judge")  # these read passages or lessons from the library first; the others read only the draft
NEEDED = ("changes", "judge")  # without these there is no review; another part that can't be used is left out, and the page says so
PART_NAMES = {"line_comments": "notes on single sentences", "ask": "questions about single sentences", "tighten": "shorter versions of sentences",
              "keep": "what works, and small errors"}
# Which kinds of line comments a review asks for, and how many. The other modes have their own idea of a comment, so there it stays one job.
KINDS = {"comprehensive": {"ask": 3, "tighten": 3}, "line_by_line": {"ask": 5, "tighten": 5}, "conciseness": {"tighten": 8}}


def _with_already(notes: dict) -> dict:
    """After its question each note names the words of the essay that already answer it, if there are any: whoever has to look for them finds out that
    nothing is missing there, and the note goes (engine.answered_already)."""
    return _items(0, notes["maxItems"], **notes["items"]["properties"], already=STR)


def part_schemas(mode_name: str, mode: dict, include_prompt: bool, has_sources: bool = True) -> dict[str, dict]:
    whole, kinds = ollama_schema(mode, include_prompt, has_sources)["properties"], mode.get("kinds") or KINDS.get(mode_name)
    out = {}
    for job, fields in PARTS.items():
        props = {k: whole[k] for k in fields if k in whole}
        if job in ("ask", "tighten"):
            if not kinds or job not in kinds:
                continue
            item = {k: v for k, v in whole["line_comments"]["items"]["properties"].items() if k != ("suggestion" if job == "ask" else "question")}
            props = {"line_comments": _items(0, kinds[job], **item)}
        elif job == "line_comments" and kinds:
            continue
        if job in ("ask", "line_comments"):
            props = {k: _with_already(v) for k, v in props.items()}
        if job == "changes":  # a strong draft may need none, and has to be able to say so
            props = {k: v | {"minItems": 0} for k, v in props.items()}
        if props:
            out[job] = {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}
    return out


def together(parts: dict[str, dict]) -> dict:
    """One report from the parts that are there, finished or not ("" is a report written in one answer). Line comments remember their job."""
    out: dict = dict(parts.get("", {}))
    for job in (j for j in PARTS if j in parts):
        for k, v in parts[job].items():
            if k == "line_comments" and job in ("ask", "tighten") and isinstance(v, list):
                v = [c | {"kind": job} if isinstance(c, dict) else c for c in v]
            out[k] = out[k] + v if k in out and isinstance(v, list) else v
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
    props: dict = {"changes": _items(1, mode.get("changes", 4), **change)}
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
