"""Review engine: deterministic analysis + retrieval + one constrained local-LLM call + strict validation."""
import json
import re

from pydantic import ValidationError

from ..llm.base import LLMUnavailable
from ..llm.registry import get_provider
from .modes import MODES, SCORE_RUBRIC
from .prompts import build_prompts
from .schema import ReviewReport, ollama_schema
from .text_stats import analyze, locate_quote, paragraphs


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


VAGUE_RE = re.compile(r"\b(add (more )?(detail|depth|specifics|examples?)|more (specific|detail(ed)?|vivid|descriptive|engaging)|be (more )?specific|elaborate( on| further)?|expand (on )?(this|it)|show,? (don'?t|do not) tell|strengthen (this|it|the)|make (this|it) (more )?(engaging|compelling|interesting|stronger|better|clearer)|consider (revising|rephrasing|rewording|improving)|could be (improved|stronger|better|clearer)|needs? (work|improvement|polish)|good job|well done|nice (job|imagery|work)|great (job|work|essay)|lacks? (specificity|detail|depth|clarity|focus)|could benefit from|more specific details?|as per the principles|not fully earned|could be more (focused|polished|connected|earned))\b", re.I)
STOP = set("the a an and or but of to in on at for with is are was were be been it this that these those i my me we our you your as by from not so very just".split())


def _content_words(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z']{3,}", (s or "").lower()) if w not in STOP}


def is_generic(comment: str, quote: str = "", suggestion: str = "") -> bool:
    """A comment is generic if it is mostly a stock phrase and engages with nothing in the quoted passage."""
    c = (comment or "").strip()
    if not c:
        return True
    words = c.split()
    if VAGUE_RE.search(c):
        anchored = len(_content_words(c) & _content_words(quote)) >= 2 or bool(re.search(r"\[?P\d+\]?|['\"“‘][^'\"”’]{3,}['\"”’]", c))
        if not anchored and not suggestion.strip():
            return True
        if len(words) < 7 and not suggestion.strip():
            return True
    return len(words) < 4 and not suggestion.strip()


REPLACE_RE = re.compile(r"""^\s*(?:replace|change|rewrite|revise)\s+["'“‘](?P<old>.+?)["'”’]\s+(?:with|to|as)\s+["'“‘](?P<new>.+?)["'”’]\.?\s*$""", re.I | re.S)


def normalize_suggestion(suggestion: str, quote: str) -> str:
    """Turn instruction-style suggestions ("Replace 'x' with 'y'") into the replacement text for the quoted passage.
    Returns "" when the suggestion is an instruction that can't be applied safely."""
    sug = (suggestion or "").strip()
    if not sug:
        return ""
    m2 = re.match(r"""^\s*(?:replace (?:it |this )?with|rewrite (?:it )?as|revise (?:it )?to|change (?:it )?to|try)\s*:?\s*["'“‘](?P<new>.+)["'”’]\.?\s*$""", sug, re.I | re.S)
    if m2:
        return m2.group("new").strip()
    m = REPLACE_RE.match(sug)
    if m:
        old, new = m.group("old").strip(), m.group("new").strip()
        if old and old in quote:
            return quote.replace(old, new, 1)
        if old.strip(" .") == quote.strip(" ."):
            return new
        return ""
    if re.match(r"^\s*(consider|try|you (could|should|might)|add|remove|cut|delete|explain|describe|replace|change)\b", sug, re.I) and len(set(sug.lower().split()) & set(quote.lower().split())) < 3:
        return ""  # advice, not a rewrite: keep it out of the one-click replacement
    return sug.strip('"“”')


def restates_quote(point: str, quote: str) -> bool:
    """True when a 'critique' is just the quoted passage (plus a paragraph label) with no judgement of its own."""
    from .prompts import strip_labels
    pw, qw = _content_words(strip_labels(point)), _content_words(quote)
    return bool(quote) and len(pw - qw) < 3 and len(pw & qw) >= 3


def validate_report(report: ReviewReport, text: str, allowed_source_ids: set[str]) -> tuple[dict, dict]:
    """Attach offsets to every quote; drop fabricated quotes; record what was removed."""
    from .prompts import strip_labels
    stats = {"quotes_checked": 0, "quotes_verified": 0, "quotes_removed": [], "items_dropped": 0, "source_ids_removed": [], "generic_dropped": 0, "duplicates_dropped": 0}

    paras = paragraphs(text)

    def check(q: str):
        q = strip_labels(q)
        if not q:
            return None
        stats["quotes_checked"] += 1
        loc = locate_quote(text, q)
        if loc:
            stats["quotes_verified"] += 1
            para = next((i for i, p in enumerate(paras, 1) if p["start"] <= loc[0] < p["end"] + 1), None)
            return {"start": loc[0], "end": loc[1], "text": text[loc[0]:loc[1]], "paragraph": para}
        stats["quotes_removed"].append(q[:200])
        return False

    out = report.model_dump()
    for key in ("strengths", "weaknesses", "analyses"):
        for item in out[key]:
            r = check(item.get("quote", ""))
            item["quote_ref"] = r or None
            if r:
                item["quote"] = r["text"]
            if r is False:
                item["quote"] = ""
                item["quote_unverified"] = True
    # Weaknesses must be specific: drop stock critiques that don't engage with a verified passage.
    kept_w = []
    for w in out["weaknesses"]:
        if is_generic(w["point"], w.get("quote", "")) or restates_quote(w["point"], w.get("quote", "")) or len(w["point"].split()) < 4:
            stats["generic_dropped"] += 1
            continue
        kept_w.append(w)
    out["weaknesses"] = kept_w
    # Line comments and corrections are meaningless without a real passage: drop if unverifiable.
    for key in ("line_comments", "corrections"):
        kept, seen = [], set()
        for item in out[key]:
            r = check(item["quote"])
            if not r:
                stats["items_dropped"] += 1
                continue
            if key == "line_comments":
                if item.get("suggestion"):
                    fixed = normalize_suggestion(item["suggestion"], r["text"])
                    if fixed != item["suggestion"]:
                        stats["suggestions_normalized"] = stats.get("suggestions_normalized", 0) + 1
                    item["suggestion"] = "" if fixed.strip() == r["text"].strip() else fixed
                if is_generic(item["comment"], r["text"], item.get("suggestion", "")) or restates_quote(item["comment"], r["text"]):
                    stats["generic_dropped"] += 1
                    continue
            span = (r["start"], r["end"])
            if span in seen:
                stats["duplicates_dropped"] += 1
                continue
            seen.add(span)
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


__all__ = ["run_review", "ReviewError", "LLMUnavailable", "validate_report", "is_generic"]
