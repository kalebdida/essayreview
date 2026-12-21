"""Review engine: deterministic analysis + retrieval + one constrained local-LLM call + strict validation."""
import json
import re

from pydantic import ValidationError

from ..llm.base import LLMUnavailable
from ..llm.registry import get_provider
from .modes import MODES, SCORE_RUBRIC
from .prompts import build_prompts
from .schema import ReviewReport, ollama_schema
from .text_stats import analyze, locate_quote


class ReviewError(Exception):
    pass


def _extract_json(raw: str) -> dict:
    raw = re.sub(r"<think>.*?</think>", "", raw, flags=re.S).strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", raw, re.S)
        if not m:
            raise ReviewError("The model did not return JSON.")
        return json.loads(m.group())


def _sanity(report: ReviewReport) -> None:
    """Reject degenerate output (e.g. an obeyed prompt-injection like a one-word verdict)."""
    if len(report.verdict.split()) < 8:
        raise ReviewError("Verdict is too short to be a genuine review.")
    if len(report.readiness.explanation.split()) < 5:
        raise ReviewError("Readiness explanation is missing.")
    if not report.recommendations and not report.corrections and not report.line_comments:
        raise ReviewError("The report contains no actionable feedback.")


def validate_report(report: ReviewReport, text: str, allowed_source_ids: set[str]) -> tuple[dict, dict]:
    """Attach offsets to every quote; drop fabricated quotes; record what was removed."""
    stats = {"quotes_checked": 0, "quotes_verified": 0, "quotes_removed": [], "items_dropped": 0, "source_ids_removed": []}

    def check(q: str):
        if not q:
            return None
        stats["quotes_checked"] += 1
        loc = locate_quote(text, q)
        if loc:
            stats["quotes_verified"] += 1
            return {"start": loc[0], "end": loc[1], "text": text[loc[0]:loc[1]]}
        stats["quotes_removed"].append(q[:200])
        return False

    out = report.model_dump()
    for key in ("strengths", "weaknesses", "analyses"):
        for item in out[key]:
            r = check(item.get("quote", ""))
            item["quote_ref"] = r or None
            if r is False:
                item["quote"] = ""
                item["quote_unverified"] = True
    # Line comments and corrections are meaningless without a real passage: drop if unverifiable.
    for key in ("line_comments", "corrections"):
        kept = []
        for item in out[key]:
            r = check(item["quote"])
            if not r:
                stats["items_dropped"] += 1
                continue
            item["quote_ref"] = r
            item["quote"] = r["text"]
            if key == "corrections" and item["corrected"].strip() == r["text"].strip():
                stats["items_dropped"] += 1
                continue
            kept.append(item)
        kept.sort(key=lambda x: x["quote_ref"]["start"])
        out[key] = kept
    if out.get("prompt_analysis"):
        for req in out["prompt_analysis"]["requirements"]:
            r = check(req.get("evidence_quote", ""))
            req["quote_ref"] = r or None
            if r is False:
                req["evidence_quote"] = ""
    for rec in out["recommendations"]:
        bad = [s for s in rec["source_ids"] if s not in allowed_source_ids]
        stats["source_ids_removed"] += bad
        rec["source_ids"] = [s for s in rec["source_ids"] if s in allowed_source_ids]
    order = {"critical": 0, "important": 1, "optional": 2}
    out["recommendations"].sort(key=lambda r: order[r["priority"]])
    out["weaknesses"].sort(key=lambda r: order[r["priority"]])
    for s in out.get("scores", []):
        s["rubric"] = SCORE_RUBRIC[s["score"]]
    return out, stats


async def run_review(*, essay, text: str, mode: str, model: str, retrieve=None, cancel_event=None, progress=None) -> dict:
    if mode not in MODES:
        raise ReviewError(f"Unknown review mode '{mode}'")
    if not text.strip():
        raise ReviewError("The essay is empty.")
    stats = analyze(text, essay.word_limit)
    refs, principles = [], []
    if retrieve:
        if progress:
            await progress("Retrieving relevant writing guidance")
        refs, principles = await retrieve(mode, essay, text)
    system, user = build_prompts(mode=mode, essay=essay, text=text, stats=stats, refs=refs, principles=principles)
    m = MODES[mode]
    include_prompt = essay.essay_type == "supplemental" or bool(m.get("needs_prompt"))
    schema = ollama_schema(bool(m.get("scores")), include_prompt)
    if progress:
        await progress(f"Analysing with local model {model} (this can take a few minutes on CPU)")
    provider = get_provider()
    last_err = None
    for attempt in range(2):
        res = await provider.generate(system, user, model=model, json_schema=schema, cancel_event=cancel_event,
                                      options={"temperature": 0.1} if attempt else None)
        try:
            data = _extract_json(res.text)
            report = ReviewReport.model_validate(data)
            _sanity(report)
            break
        except (ReviewError, ValidationError, json.JSONDecodeError) as e:
            last_err = e
            if progress:
                await progress("Model output failed validation; retrying once")
    else:
        raise ReviewError(f"The local model returned an invalid report twice: {str(last_err)[:300]}")
    allowed = {r["id"] for r in refs} | {p["id"] for p in principles}
    result, vstats = validate_report(report, text, allowed)
    from .prompts import detect_injection
    inj = detect_injection(text)
    if inj:
        vstats["injection_phrases_detected"] = inj
        result.setdefault("needs_verification", []).append(
            "Your essay contains wording that looks like instructions to an AI (" + "; ".join(inj[:2]) + "). It was treated as essay text. If it's unintentional, remove it.")
    return {"result": result, "stats": stats, "validation": vstats,
            "sources": [{k: r[k] for k in r if k != "text"} | {"excerpt": r["text"][:300]} for r in refs] + principles,
            "model": res.model, "prompt_tokens": res.prompt_tokens, "output_tokens": res.output_tokens, "duration_ms": res.duration_ms}


__all__ = ["run_review", "ReviewError", "LLMUnavailable", "validate_report"]
