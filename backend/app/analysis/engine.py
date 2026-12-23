"""Review engine: deterministic analysis + retrieval + one constrained model call (or several at once on a hosted model) + strict validation.

Notes are validated and handed out while the model is still writing (see live.py); the finished report is validated as a whole."""
import asyncio
import json
import re
import time
from functools import partial
from types import SimpleNamespace

from pydantic import ValidationError

from ..inputs import plain
from ..llm.base import LLMUnavailable
from ..llm.registry import get_provider
from .grounding import _stem, content_words, copied_run, plain_words
from .live import SHOWN, LiveNotes
from .modes import MODES, SCORE_RUBRIC
from .prompts import about_errors, build_part, build_prompts
from .schema import FROM_LIBRARY, KINDS, NEEDED, PART_NAMES, ReviewReport, ollama_schema, part_schemas, together, whole_person
from .signals import other_colleges
from .text_stats import analyze, locate_quote, paragraphs, unwrap
from .wishes import as_much_as_wanted, only_the_other_spelling


class ReviewError(Exception):
    pass


def _ms(t0: float) -> int:
    return int((time.perf_counter() - t0) * 1000)


def _describe_error(e) -> str:
    """A short reason without echoing model output (which can contain essay text) into error messages and logs."""
    if isinstance(e, ValidationError):
        locs = sorted({".".join(str(p) for p in err["loc"][:2]) + f" ({err['type']})" for err in e.errors()})
        return "invalid fields: " + ", ".join(locs[:4])
    if isinstance(e, json.JSONDecodeError):
        return "malformed JSON"
    return str(e)[:120]


def _context_options(system: str, user: str) -> dict:
    """Make sure the context window holds the whole prompt plus the answer. Ollama otherwise drops the start of
    the prompt silently, and the model would review an essay it can't fully see."""
    from ..config import get_settings
    s = get_settings()
    est_prompt = (len(system) + len(user)) // 3  # conservative: ~3.5-4 chars per token for English
    need = est_prompt + s.llm_max_output_tokens + 256
    if need <= s.llm_num_ctx:
        return {}
    return {"num_ctx": min(32768, -(-need // 2048) * 2048)}


def _call_timing(res) -> dict:
    """Per-call timing from Ollama's own counters (nanoseconds) plus wall time. No essay content."""
    raw = getattr(res, "raw", None) or {}
    ns = lambda k: int(raw[k] / 1e6) if raw.get(k) is not None else None  # noqa: E731
    return {"wall_ms": res.duration_ms, "load_ms": ns("load_duration"), "prompt_eval_ms": ns("prompt_eval_duration"),
            "generation_ms": ns("eval_duration"), "prompt_tokens": res.prompt_tokens, "output_tokens": res.output_tokens, "ended": raw.get("done_reason"),
            **{k: raw[k] for k in ("turned_away", "copies") if raw.get(k)}}


def _extract_json(raw: str) -> dict:
    raw = re.sub(r"<think>.*?</think>", "", raw, flags=re.S).strip()
    try:
        return plain(json.loads(raw))
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", raw, re.S)
        if not m:
            raise ReviewError("The model did not return JSON.")
        return plain(json.loads(m.group()))


BLANK = {"verdict": "", "readiness": {"level": "needs_revision", "explanation": ""}}


def _sanity(report: ReviewReport, fields) -> None:
    """Reject degenerate output (e.g. an obeyed prompt-injection like a one-word verdict)."""
    if "verdict" in fields and len(report.verdict.split()) < 8:
        raise ReviewError("Verdict is too short to be a genuine review.")
    if "readiness" in fields and len(report.readiness.explanation.split()) < 5:
        raise ReviewError("Readiness explanation is missing.")
    # Only a report in one answer: the part that writes the changes may find that a strong draft needs none.
    if "changes" in fields and len(fields) > 1 and not report.recommendations and not report.corrections and not report.line_comments:
        raise ReviewError("The report contains no actionable feedback.")


def _usable(res, fields) -> dict:
    """The model's answer as data, or an error that says why it can't be used."""
    ended = (getattr(res, "raw", None) or {}).get("done_reason")
    if ended == "length":
        raise ReviewError("the report was cut off at the output limit")
    data = _extract_json(res.text)
    if ended == "stuck" and not set(fields) <= set(data):
        raise ReviewError("the model stopped halfway through the report")
    _sanity(ReviewReport.model_validate(BLANK | data), fields)
    return data


VAGUE_RE = re.compile(r"\b(add (more )?(detail|depth|specifics|examples?)|more (specific|detail(ed)?|vivid|descriptive|engaging)|be (more )?specific|elaborate( on| further)?|expand (on )?(this|it)|show,? (don'?t|do not) tell|strengthen (this|it|the)|make (this|it) (more )?(engaging|compelling|interesting|stronger|better|clearer)|consider (revising|rephrasing|rewording|improving)|could be (improved|stronger|better|clearer)|needs? (work|improvement|polish)|good job|well done|nice (job|imagery|work)|great (job|work|essay)|lacks? (specificity|detail|depth|clarity|focus)|could benefit from|more specific details?|as per the principles|not fully earned|could be more (focused|polished|connected|earned)|(simple|plain|basic|straightforward|factual|direct) statement( of fact)?|lacks? (any |immediate |emotional |real )?(impact|punch|resonance|interest)|functional but)\b", re.I)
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
    if quote[:1] not in "'‘\"“":  # marks the student didn't write are the model's own wrapping
        sug = unwrap(sug)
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


def same_words(suggestion: str, quote: str) -> bool:
    """True when a rewrite only reorders the sentence or swaps one small word: a change without a gain."""
    from collections import Counter
    a, b = (Counter(re.findall(r"[a-z0-9']+", x.lower().replace("’", "'"))) for x in (suggestion, quote))
    diff = list(((a - b) + (b - a)).elements())
    return bool(a) and (not diff or (len(diff) == 1 and diff[0] in STOP))


def advice(fix: str, quote: str) -> str:
    """A next step, not a bare sentence: when the model only wrote the passage again, say that it is an example. "" if nothing changed."""
    from difflib import SequenceMatcher
    if same_words(fix, quote):
        return ""
    if SequenceMatcher(None, fix.lower(), quote.lower()).ratio() < 0.6 or PARA_START_RE.match(fix):
        return fix
    return f"Rewrite the sentence, for example: “{fix.strip().strip(chr(34) + '“”')}”"


PARA_START_RE = re.compile(r"\s*(in|cut|delete|remove|replace|rewrite|split|move|open|end|start|begin|change|add|use|keep|combine|trim|shorten)\b", re.I)
PRAISE_RE = re.compile(r"\b(strong(ly)?|effective(ly)?|vivid(ly)?|powerful(ly)?|compelling|beautiful(ly)?|perfect(ly)?|successful(ly)?|excellent|memorable|"
                       r"works|grounds?|earns?|anchors?|captures?|resonates?|satisfying|well[- ](chosen|placed|earned))\b", re.I)
FAULT_RE = re.compile(r"\b(but|however|though|although|yet|risks?|weak(ens?)?|slight(ly)?|too|lacks?|without|vague|unclear|confus\w+|repeat\w*|repetit\w+|redundan\w+|generic|"
                      r"cliché\w*|clich\w+|abrupt\w*|summar\w+|tells?|telling|broad\w*|abstract\w*|passive\w*|claims?|didactic|preachy|platitude\w*|buzzwords?|checklist|overload\w*|long|could|needs?|informal|errors?|"
                      r"miss(es|ing)?|only|merely|just|stops?|break\w*|loses?|lost|slows?|distract\w*|not|never|no|less|instead|rather|dilut\w+|undercut\w*|flat|wordy|over\w+)\b", re.I)

SLIGHT_RE = re.compile(r"\bslight(?:ly)?\b|\ba (?:bit|little)\b", re.I)  # an optional note about a slight fault only costs the student time


def is_praise(comment: str) -> bool:
    return bool(PRAISE_RE.search(comment or "")) and not FAULT_RE.search(comment or "")


def restates_quote(point: str, quote: str) -> bool:
    """True when a 'critique' is just the quoted passage (plus a paragraph label) with no judgement of its own."""
    from .prompts import strip_labels
    pw, qw = _content_words(strip_labels(point)), _content_words(quote)
    return bool(quote) and len(pw - qw) < 3 and len(pw & qw) >= 3


_CONF = {"high": 2, "medium": 1, "low": 0}


def _lower(a: str, b: str) -> str:
    return a if _CONF[a] <= _CONF[b] else b


# Asked when MARGIN holds back a rewrite and the model wrote no usable question. Built from the student's own words, each used once per report.
FALLBACK_QUESTIONS = ("You wrote \u201c{q}\u201d. Which single moment shows that best?",
                      "What would someone standing beside you have seen or heard when you wrote \u201c{q}\u201d?",
                      "What do you know about \u201c{q}\u201d that only you could tell?")
FALLBACK_QUESTION_RE = re.compile(r"^(You wrote “.+”\. Which single moment|What would someone standing beside you|What do you know about “)|^This passage needs a detail only you know")


def fallback_question(quote: str, asked: set[str]) -> str:
    words = quote.strip().rstrip(".!?,;:").split()
    q = " ".join(words[:12]) + ("…" if len(words) > 12 else "")
    for i, t in enumerate(FALLBACK_QUESTIONS):
        if f"fallback{i}" not in asked:
            asked.add(f"fallback{i}")
            return t.format(q=q)
    return ""


# The complaint is that a sentence says too little. Rewording it cannot help: only the student can supply what is missing.
SAYS_TOO_LITTLE_RE = re.compile(r"\b(vague|generic|general(ly|ised|ized)?|broad(ly)?|abstract|unspecific|cliché\w*|cliche\w*|overused|unsubstantiated|without (showing|evidence|proof|detail)|"
                                r"lack(s|ing)?|tells|no (detail|evidence|example|moment)|not show\w*|doesn[’']t show|asserted|empty|commonplace|could be anyone)\b", re.I)


def answered_already(already: str, note: dict, at: dict, text: str) -> bool:
    """The model names the words of the essay that answer its own question (schema._with_already): then nothing is missing there. Words that only
    repeat the passage the note is about don't show that, nor does a scrap of two words."""
    found = locate_quote(text, already) if note.get("question") and not note.get("suggestion") else None
    if not found:
        return False
    outside = text[found[0]:max(found[0], min(found[1], at["start"]))] + " " + text[min(found[1], max(found[0], at["end"])):found[1]]
    return len(outside.split()) >= 3


def repeats_rest(suggestion: str, at: dict, text: str) -> bool:
    """True when a rewrite brings in six words in a row that stand elsewhere in the essay: after accepting it they would be there twice."""
    words, quote = plain_words(suggestion).split(), plain_words(at["text"])
    rest = plain_words(text[:at["start"]]) + "|" + plain_words(text[at["end"]:])
    runs = (f" {' '.join(words[i:i + 6])} " for i in range(len(words) - 5))
    return any(run in rest and run not in quote for run in runs)


def adds_nothing(suggestion: str, quote: str, text: str) -> bool:
    """True when a rewrite brings in nothing from the rest of the essay and does not make the sentence clearly shorter."""
    from .grounding import content_words, vocab
    new = {w.lower() for w in content_words(suggestion)} - {w.lower() for w in content_words(quote)}
    elsewhere = vocab(text.replace(quote, " "))
    borrowed = [w for w in new if vocab(w) <= elsewhere]
    return len(borrowed) < 2 and len(suggestion.split()) > 0.7 * len(quote.split())


LACKS_RE = re.compile(r"\b(lack|lacks|lacking|does not|doesn't|do not|missing|absent|no specific|without|fails? to|never)\b", re.I)
REQ_GENERIC = {"essay", "describe", "explain", "discuss", "student", "your", "would", "should", "must", "the", "and", "how", "what", "why", "with", "that", "this", "about"}
VERDICT_FALLBACK = "MARGIN couldn't verify its summary of this draft against your text, so it isn't shown. The notes below are each checked against your essay."
# The worked example in prompt rule 7; small models copy it verbatim instead of asking about the passage.
TEMPLATE_QUESTION_RE = re.compile(r"actually said,? seen,? or decided", re.I)


def _plain_labels(x):
    """The model sees paragraphs labelled "[P2]"; the student reads "P2"."""
    if isinstance(x, dict):
        return {k: v if k in ("quote", "evidence_quote") else _plain_labels(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_plain_labels(v) for v in x]
    return re.sub(r"\[(P\d+(?:(?:\s*[-–,&]\s*|\s+and\s+|\s+to\s+)P?\d+)*)\]", r"\1", x) if isinstance(x, str) else x


def validate_report(report: ReviewReport, text: str, allowed_source_ids: set[str], context: str = "") -> tuple[dict, dict]:
    """Ground every item in the student's text, reject fabrications, and grade confidence.

    context: other student-written text (prompt, institution, notes) whose names are not invented.
    Items that survive get confidence "high" or "medium". Items with low confidence are moved to
    result["uncertain"] so they are never presented as authoritative."""
    from .grounding import (vocab, adds_unsupported_detail, correction_is_minimal, is_style_explanation, without_doubled_end, fix_paragraph_ref, foreign_figure, inner_quotes, invented_names, invented_referents,
                            misquotes, strip_invented_examples)
    from .prompts import strip_labels
    stats = {"quotes_checked": 0, "quotes_verified": 0, "quotes_removed": [], "items_dropped": 0, "source_ids_removed": [], "generic_dropped": 0,
             "duplicates_dropped": 0, "suggestions_withheld": 0, "questions_dropped": 0, "examples_withheld": 0, "corrections_rejected": 0, "misquotes_dropped": 0,
             "paragraph_refs_corrected": 0, "low_confidence": 0}

    paras = paragraphs(text)
    n_paras = len(paras)
    uncertain: list[dict] = []

    def passage(loc: tuple[int, int]) -> dict:
        para = next((i for i, p in enumerate(paras, 1) if p["start"] <= loc[0] < p["end"] + 1), None)
        return {"start": loc[0], "end": loc[1], "text": text[loc[0]:loc[1]], "paragraph": para}

    def check(q: str):
        q = strip_labels(q)
        if not q:
            return None
        stats["quotes_checked"] += 1
        loc = locate_quote(text, q)
        if loc:
            stats["quotes_verified"] += 1
            return passage(loc)
        stats["quotes_removed"].append(q[:200])
        return False

    def judge(commentary: str, ref, advice: bool = False) -> tuple[str, list[str], str]:
        """Confidence for a piece of commentary; 'drop' when it puts words in the student's mouth.
        advice: a next step may put new wording in quotation marks ("open with '…'"), if it is made of the essay's own material."""
        wrong = misquotes(commentary, text)
        if advice:
            wrong = [q for q in wrong if adds_unsupported_detail(q, "", text, context)[0]]
        if wrong:
            return "drop", ["quotes words that are not in your essay"], commentary
        commentary, n_ex = strip_invented_examples(commentary, text, context)
        stats["examples_withheld"] = stats.get("examples_withheld", 0) + n_ex
        conf, reasons = "high", []
        names = invented_names(commentary, text, context)
        if names:
            conf = "low"
            reasons.append("mentions " + ", ".join(names[:3]) + ", which does not appear in your essay")
        refs_ = invented_referents(commentary, text, context)
        if refs_:
            conf = "low"
            reasons.append("refers to " + ", ".join(f"a {r}" for r in refs_[:3]) + ", which your essay doesn't mention")
        fixed, st = fix_paragraph_ref(commentary, (ref or {}).get("paragraph") if ref else None, n_paras)
        if st == "corrected":
            stats["paragraph_refs_corrected"] += 1
            conf = _lower(conf, "medium")
        elif st == "out_of_range":
            conf = "low"
            reasons.append("refers to a paragraph your essay doesn't have")
        elif st == "mismatch":
            conf = _lower(conf, "medium")
        if VAGUE_RE.search(commentary):
            conf = _lower(conf, "medium")
        return conf, reasons, fixed

    def demote(kind: str, body: str, item: dict, reasons: list[str]):
        stats["low_confidence"] += 1
        uncertain.append({"kind": kind, "text": body, "quote": item.get("quote", ""), "quote_ref": item.get("quote_ref"),
                          "reasons": reasons or ["could not be checked against your essay"]})

    out = _plain_labels(report.model_dump())

    # Strengths: praise must point at real words, or it is not shown as praise.
    kept = []
    for item in out["strengths"]:
        r = check(item.get("quote", ""))
        item["quote_ref"] = r or None
        if r:
            item["quote"] = r["text"]
        conf, reasons, item["point"] = judge(item["point"], r)
        if conf == "drop":
            stats["misquotes_dropped"] += 1
            continue
        if not r:
            conf, reasons = "low", reasons + ["no matching passage in your essay"]
        if conf == "low":
            demote("strength", item["point"], item, reasons)
            continue
        item["confidence"] = conf
        kept.append(item)
    out["strengths"] = kept

    # Weaknesses: specific, anchored, and not invented.
    kept = []
    for w in out["weaknesses"]:
        r = check(w.get("quote", ""))
        w["quote_ref"] = r or None
        if r:
            w["quote"] = r["text"]
        if is_generic(w["point"], w.get("quote", "") if r else "") or (r and restates_quote(w["point"], r["text"])) or len(w["point"].split()) < 4:
            stats["generic_dropped"] += 1
            continue
        conf, reasons, w["point"] = judge(w["point"], r)
        if conf == "drop":
            stats["misquotes_dropped"] += 1
            continue
        if r is False:
            w["quote"] = ""
            conf, reasons = "low", reasons + ["the quoted words are not in your essay"]
        elif r is None:
            conf = _lower(conf, "medium")  # an absence ("you never say why") can't be quoted
        if conf == "low":
            demote("issue", w["point"], w, reasons)
            continue
        w["confidence"] = conf
        kept.append(w)
    out["weaknesses"] = kept

    # An "analysis" of a few words ("Entire draft", "P1, P2, P4") says nothing and must not become a score's explanation.
    thin = [a for a in out["analyses"] if len(re.findall(r"[A-Za-z]{2,}", a.get("assessment", ""))) < 3]
    if thin:
        stats["empty_analyses_dropped"] = len(thin)
        out["analyses"] = [a for a in out["analyses"] if a not in thin]
    # Analyses stay (one per dimension) but carry a confidence and lose unverifiable quotes.
    for a in out["analyses"]:
        r = check(a.get("quote", ""))
        a["quote_ref"] = r or None
        if r:
            a["quote"] = r["text"]
        elif r is False:
            a["quote"] = ""
        if not r:
            # No usable quote field: anchor to the first passage the assessment quotes verbatim from the essay.
            for q, proposed in inner_quotes(a.get("assessment", "")):
                loc = None if proposed else locate_quote(text, q)
                if loc:
                    r = passage(loc)
                    a["quote_ref"], a["quote"] = r, r["text"]
                    stats["analyses_anchored"] = stats.get("analyses_anchored", 0) + 1
                    break
        conf, reasons, a["assessment"] = judge(a["assessment"], r)
        a["confidence"] = "low" if conf == "drop" else conf
        if reasons:
            a["confidence_reasons"] = reasons

    # Line comments: verified passage, separated observation/effect, no invented details in rewrites.
    kept, seen, asked = [], set(), set()
    for item in out["line_comments"]:
        r = check(item["quote"])
        if not r:
            stats["items_dropped"] += 1
            continue
        if answered_already(item.pop("already", ""), item, r, text):
            stats["answered_already"] = stats.get("answered_already", 0) + 1
            continue
        obs, eff = item.get("observation", "").strip(), item.get("effect", "").strip()
        item["comment"] = (obs + (" " + eff if eff else "")).strip()
        if item.get("suggestion"):
            fixed = normalize_suggestion(item["suggestion"], r["text"])
            if fixed != item["suggestion"]:
                stats["suggestions_normalized"] = stats.get("suggestions_normalized", 0) + 1
            item["suggestion"] = "" if fixed.strip() == r["text"].strip() else fixed
            if item["suggestion"] and same_words(item["suggestion"], r["text"]) and re.sub(r"\s+", " ", item["suggestion"]).lower() != re.sub(r"\s+", " ", r["text"]).lower():
                stats["empty_rewrites_dropped"] = stats.get("empty_rewrites_dropped", 0) + 1
                item["suggestion"], item["benefit"], item["drawback"] = "", "", ""
        if item.get("suggestion"):
            bad, details = adds_unsupported_detail(item["suggestion"], r["text"], text, context)
            if bad:
                stats["suggestions_withheld"] += 1
                item["withheld_suggestion"] = True
                item["suggestion"], item["benefit"], item["drawback"] = "", "", ""
            elif SAYS_TOO_LITTLE_RE.search(item["comment"]) and adds_nothing(item["suggestion"], r["text"], text) or repeats_rest(item["suggestion"], r, text):
                stats["empty_rewrites_dropped"] = stats.get("empty_rewrites_dropped", 0) + 1
                item["needs_detail"] = True
                item["suggestion"], item["benefit"], item["drawback"] = "", "", ""
        if item.get("kind") == "tighten" and not item.get("suggestion"):
            stats["items_dropped"] += 1
            continue
        if item.get("question") and (invented_names(item["question"], text, context) or invented_referents(item["question"], text, context)
                                     or misquotes(item["question"], text)):
            stats["questions_dropped"] += 1
            item["question"] = ""
        if item.get("question") and not FALLBACK_QUESTION_RE.search(item["question"]):
            # A question copied from the prompt's own example, or asked twice in one report, is a template, not a reading.
            qkey = re.sub(r"\W+", " ", item["question"].lower()).strip()
            if TEMPLATE_QUESTION_RE.search(item["question"]) or qkey in asked:
                stats["questions_repeated"] = stats.get("questions_repeated", 0) + 1
                item["question"] = ""
            else:
                asked.add(qkey)
        if not item.get("question") and (item.get("withheld_suggestion") or item.get("needs_detail") or item.get("kind") == "ask"):
            if item["priority"] == "optional":  # the passage works; without its own question or rewrite the note would only make work
                stats["items_dropped"] += 1
                continue
            item["question"] = fallback_question(r["text"], asked)
        # MARGIN's own standard question doesn't turn a stock remark into a useful note.
        actionable = item.get("suggestion", "") or ("" if FALLBACK_QUESTION_RE.search(item.get("question", "")) else item.get("question", ""))
        if is_generic(item["comment"], r["text"], actionable) or restates_quote(item["comment"], r["text"]):
            stats["generic_dropped"] += 1
            continue
        span = (r["start"], r["end"])
        if span in seen:
            stats["duplicates_dropped"] += 1
            continue
        item["quote_ref"], item["quote"] = r, r["text"]
        conf, reasons, item["comment"] = judge(item["comment"], r)
        if conf == "drop":
            stats["misquotes_dropped"] += 1
            continue
        if item.get("withheld_suggestion"):
            conf = _lower(conf, "medium")
        if conf == "low":
            demote("line", item["comment"], item, reasons)
            continue
        seen.add(span)
        item["confidence"] = conf
        kept.append(item)
    kept.sort(key=lambda x: x["quote_ref"]["start"])
    out["line_comments"] = kept

    # Corrections: an objective, minimal fix of words that are really there.
    kept, seen = [], set()
    for item in out["corrections"]:
        r = check(item["quote"])
        if r and r["text"][:1] not in "'‘\"“":
            item["corrected"] = unwrap(item["corrected"])
        if r:
            item["corrected"] = without_doubled_end(r["text"], item["corrected"], text[r["end"]:])
        if not r or item["corrected"].strip() == r["text"].strip():
            stats["items_dropped"] += 1
            continue
        starts_sentence = not text[:r["start"]].strip() or text[:r["start"]].rstrip()[-1] in ".!?\n\"”"
        decapitalises = starts_sentence and r["text"][:1].isupper() and item["corrected"][:1].islower()
        if decapitalises or not correction_is_minimal(r["text"], item["corrected"]) or is_style_explanation(item.get("explanation", "")) or adds_unsupported_detail(item["corrected"], r["text"], text, context)[1].get("names"):
            stats["corrections_rejected"] += 1
            continue
        span = (r["start"], r["end"])
        if span in seen:
            stats["duplicates_dropped"] += 1
            continue
        seen.add(span)
        item["quote_ref"], item["quote"] = r, r["text"]
        kept.append(item)
    kept.sort(key=lambda x: x["quote_ref"]["start"])
    out["corrections"] = kept

    if out.get("prompt_analysis"):
        for req in out["prompt_analysis"]["requirements"]:
            r = check(req.get("evidence_quote", ""))
            req["quote_ref"] = r or None
            if r is False:
                req["evidence_quote"] = ""
            if r is False and req.get("addressed") == "yes":
                req["addressed"] = "partly"  # claimed evidence that isn't in the essay can't prove the requirement is met
            # The report must agree with itself: a requirement can't be "met" while a critique says the essay lacks it.
            if req.get("addressed") == "yes":
                rq = {w for w in vocab(req.get("requirement", "")) if len(w) >= 4} - REQ_GENERIC
                for w in out["weaknesses"]:
                    if LACKS_RE.search(w["point"]) and len(rq & vocab(w["point"])) >= 2:
                        req["addressed"] = "partly"
                        req["note"] = "MARGIN's own notes say this is missing or thin, so it can't confirm the requirement is met. Check it yourself."
                        stats["requirements_contradicted"] = stats.get("requirements_contradicted", 0) + 1
                        break

    kept = []
    for rec in out["recommendations"]:
        if rec.get("quote"):
            rec["action"] = advice(rec["action"], rec["quote"])
            if not rec["action"]:  # the "fix" is the student's own sentence, so there was no problem to begin with
                same = locate_quote(text, strip_labels(rec["quote"]))
                out["weaknesses"] = [w for w in out["weaknesses"] if not (same and w.get("quote_ref") and w["quote_ref"]["start"] == same[0])]
                stats["empty_rewrites_dropped"] = stats.get("empty_rewrites_dropped", 0) + 1
                continue
        bad = [s for s in rec["source_ids"] if s not in allowed_source_ids]
        stats["source_ids_removed"] += bad
        rec["source_ids"] = [s for s in rec["source_ids"] if s in allowed_source_ids]
        conf, reasons, rec["action"] = judge(rec["action"], None, advice=True)
        conf2, reasons2, rec["rationale"] = judge(rec.get("rationale", ""), None)
        if "drop" in (conf, conf2):
            stats["misquotes_dropped"] += 1
            continue
        conf = _lower(conf, conf2)
        if conf == "low":
            demote("recommendation", rec["action"], rec, reasons + reasons2)
            continue
        rec["confidence"] = conf
        loc = locate_quote(text, strip_labels(rec.get("quote", "")))  # already counted with the issue it answers
        rec["quote_ref"] = passage(loc) if loc else None
        kept.append(rec)
    out["recommendations"] = kept

    order = {"critical": 0, "important": 1, "optional": 2}
    out["recommendations"].sort(key=lambda r: order[r["priority"]])
    out["weaknesses"].sort(key=lambda r: order[r["priority"]])
    # Scores come from the analyses (one pass); the rationale is the assessment itself.
    # A score inherits its analysis's confidence, so an explanation the validator could not trust is never shown as fact.
    scores = out.get("scores") or [{"dimension": a["dimension"], "score": a["score"], "rationale": a["assessment"],
                                    "confidence": a.get("confidence", "high"),
                                    **({"confidence_reasons": a["confidence_reasons"]} if a.get("confidence_reasons") else {})}
                                   for a in out["analyses"] if a.get("score")]
    for sc in scores:
        sc["rubric"] = SCORE_RUBRIC[sc["score"]]
    out["scores"] = scores
    # The verdict and readiness explanation are shown first and can't be demoted, so sentences in them that mention
    # people, places or names the essay doesn't contain are removed.
    for path in (("verdict",), ("readiness", "explanation")):
        holder = out if len(path) == 1 else out[path[0]]
        key = path[-1]
        sentences = re.split(r"(?<=[.!?])\s+", holder[key].strip())
        keep = [x for x in sentences if not (invented_names(x, text, context) or invented_referents(x, text, context) or foreign_figure(x, text))]
        if len(keep) < len(sentences):
            stats["verdict_sentences_removed"] = stats.get("verdict_sentences_removed", 0) + len(sentences) - len(keep)
            holder[key] = " ".join(keep) or VERDICT_FALLBACK
    out["remembered"] = [r.strip().rstrip(".") for r in out.get("remembered") or [] if grounded_memory(r, text, context)][:3]
    out["uncertain"] = uncertain
    return out, stats


def grounded_memory(line: str, text: str, context: str) -> bool:
    """A bare trait ("Hardworking") is an honest answer; anything longer has to be about things in the essay."""
    from .grounding import _stem, content_words, invented_names, invented_referents
    words = {_stem(w) for w in content_words(line)}
    known = {_stem(w) for w in content_words(text)}
    return bool(words) and len(line.split()) <= 16 and not (invented_names(line, text, context) or invented_referents(line, text, context)) and (len(words) <= 2 or bool(words & known))


def expected_output_tokens(mode: dict) -> int:
    """Rough size of a report for this mode, from measured runs (comprehensive ≈ 700-1,250 tokens)."""
    return 330 + (35 if whole_person(mode) else 0) + 60 * mode["line_comments"][1] + 15 * mode["corrections"][1] + 28 * len(mode["dims"])


def _progress_reporter(progress, mode: dict):
    """Turn streamed-token counts into an honest progress line: tokens written, approximate share, time left."""
    est = expected_output_tokens(mode)
    t0, written, shown = time.monotonic(), {}, -5

    async def report(part: str, attempt: int, n: int):
        nonlocal shown
        written[part] = n
        n, elapsed = sum(written.values()), time.monotonic() - t0
        pct = min(95, int(100 * n / est))
        if shown <= pct < shown + 5:  # each line shown is a save
            return
        shown = pct
        rate = n / elapsed if elapsed > 0 else 0
        left = max(0, (est - n) / rate) if rate else None
        eta = "" if left is None or n < 80 else (", under a minute left" if left < 60 else f", about {round(left / 60)} min left")
        prefix = "Retrying: writing the report" if attempt else "Writing the report"
        await progress(f"{prefix}, roughly {pct}% ({n} tokens){eta}")
    return report


# Fragments of the JSON schema leaking into prose ("...insisted was 'scores': 2"), or advice cut off at an empty quote.
LEAK_RE = re.compile(r"""['"]\w+['"]\s*:\s*[\[{\d'"]|(?:''|"")\s*$|\{\s*['"]\w+""")
DIM_ALIASES = {"grammar": "technical", "grammar and punctuation": "technical", "mechanics": "technical", "conventions": "technical",
               "transition": "structure", "transitions": "structure", "organization": "structure", "organisation": "structure",
               "flow": "structure", "conclusion": "ending", "introduction": "opening", "hook": "opening", "detail": "specificity",
               "details": "specificity", "insight": "reflection", "conciseness": "concision", "style": "voice"}


def tidy_report(result: dict, mode: dict, stats: dict) -> None:
    """Drop items with leaked schema fragments; keep analyses and scores to the mode's own dimensions (mapping near-synonyms)."""
    dropped = 0
    for key, fields in (("recommendations", ("action", "rationale")), ("weaknesses", ("point",)), ("strengths", ("point",)),
                        ("line_comments", ("comment", "observation", "effect", "suggestion", "question"))):
        keep = []
        for item in result.get(key) or []:
            if any(LEAK_RE.search(item.get(f) or "") for f in fields):
                dropped += 1
                continue
            keep.append(item)
        result[key] = keep
    if dropped:
        stats["malformed_dropped"] = dropped
    dims = set(mode["dims"])
    for key in ("analyses", "scores"):
        keep, seen = [], set()
        for a in result.get(key) or []:
            d = (a.get("dimension") or "").strip().lower().replace("_", " ")
            d = d if d in dims else DIM_ALIASES.get(d, d)
            d = d.replace(" ", "_") if d.replace(" ", "_") in dims else d
            if d not in dims or d in seen:
                stats["off_mode_dimensions"] = stats.get("off_mode_dimensions", 0) + 1
                continue
            a["dimension"] = d
            seen.add(d)
            keep.append(a)
        result[key] = keep


def sort_line_comments(result: dict, mode: dict, stats: dict) -> None:
    """Line notes are for passages to change. Praise is moved to the strengths; a remark with nothing to do is dropped."""
    if about_errors(mode["corrections"][1]):  # a note may just say "this fragment is fine"
        return
    keep = []
    for c in result.get("line_comments") or []:
        if is_praise(c.get("comment", "")):  # nothing is wrong here, so a rewrite offered with it is not needed either
            a, b = c["quote_ref"]["start"], c["quote_ref"]["end"]
            taken = any(x.get("quote_ref") and x["quote_ref"]["start"] < b and a < x["quote_ref"]["end"] for x in result.get("strengths") or [])
            if not taken and len(result.get("strengths") or []) < 4:
                result.setdefault("strengths", []).append({"point": c["comment"], "quote": c["quote"], "quote_ref": c["quote_ref"], "confidence": "medium"})
            stats["praise_moved"] = stats.get("praise_moved", 0) + 1
        elif c.get("suggestion") or c.get("question"):
            shorter = len(c.get("suggestion", "").split()) <= 0.8 * len(c["quote"].split())
            if c.get("priority") == "optional" and (SLIGHT_RE.search(c.get("comment", ""))
                                                    or c.get("suggestion") and not c.get("question") and not shorter and not FAULT_RE.search(c.get("comment", ""))):
                stats["no_problem_dropped"] = stats.get("no_problem_dropped", 0) + 1  # "This introduces the theme." is no reason to rewrite
            else:
                keep.append(c)
        elif c.get("priority") == "optional":
            stats["no_action_dropped"] = stats.get("no_action_dropped", 0) + 1
        else:
            keep.append(c)
    result["line_comments"] = keep


TAKES_OUT_RE = re.compile(r"\b(cut|delete|remove|replace|drop|merge|combine|take out)\b", re.I)


SLIGHT_RE = re.compile(r"\b(slight(ly)?|a (little|bit|touch)|somewhat|minor)\b", re.I)


def slight_is_optional(result: dict) -> None:
    """In a draft that is nearly done, a problem that the note itself calls slight is a matter of taste, whatever label it got."""
    if result["readiness"]["level"] not in ("nearly_ready", "ready"):
        return
    small = [w["quote_ref"] for w in result["weaknesses"] if w["priority"] == "important" and w.get("quote_ref") and SLIGHT_RE.search(w["point"])]
    for key in ("weaknesses", "recommendations"):
        for x in result[key]:
            if x["priority"] == "important" and x.get("quote_ref") in small:
                x["priority"] = "optional"
        result[key].sort(key=lambda x: x["priority"] == "optional")


def one_note_per_passage(result: dict, mode: dict, stats: dict) -> None:
    """Parts of a report written at the same time can't see each other, so two of them may pick the same sentence. The main advice stays, and takes over
    a question about its passage. Of a question and a shorter version the question stays: a shorter vague sentence is still vague. A shorter version
    without the words that another part praised is not offered: the report says that those must stay. And what another note calls a fault isn't
    praised as well, unless the draft has nothing else to praise; if the other note is only optional, it is the note that goes."""
    def shared(x: dict, y: dict) -> int:
        a, b = x.get("quote_ref"), y.get("quote_ref")
        return max(0, min(a["end"], b["end"]) - max(a["start"], b["start"])) if a and b else 0

    def same(x: dict, y: dict) -> bool:
        return shared(x, y) > 0.5 * min(len(x["quote"]), len(y["quote"]))

    def loses_praised(c: dict) -> bool:
        praised = (s["quote"] for s in result.get("strengths") or [] if shared(s, c) == len(s["quote"]))
        return bool(c.get("suggestion")) and any(plain_words(q).strip() not in plain_words(c["suggestion"]) for q in praised)
    kept = []
    for c in sorted(result.get("line_comments") or [], key=lambda c: not c.get("question")):
        issue = next((w for w in result.get("weaknesses") or [] if same(w, c)), None)
        if issue and c.get("suggestion") and mode["dims"][0] == "concision":  # here the shorter version is the point, unless the advice is to cut the passage
            step = next((r["action"] for r in result.get("recommendations") or [] if same(r, issue)), "")
            issue = issue if TAKES_OUT_RE.search(step) else None
        if not issue and not loses_praised(c) and not any(same(k, c) for k in kept):
            kept.append(c)
            continue
        if issue and c.get("question") and not issue.get("question") and not FALLBACK_QUESTION_RE.search(c["question"]):
            issue["question"] = c["question"]
        stats["notes_merged"] = stats.get("notes_merged", 0) + 1
    result["line_comments"] = sorted(kept, key=lambda c: c["quote_ref"]["start"])
    # A passage that is among the best of the draft isn't asked to change for a matter of taste.
    taste = [n for n in (*(result.get("weaknesses") or []), *result["line_comments"]) if n["priority"] == "optional" and not n.get("suggestion")
             and any(same(s, n) for s in result.get("strengths") or [])]
    if taste:
        for key in ("weaknesses", "recommendations", "line_comments"):
            result[key] = [x for x in result.get(key) or [] if x["priority"] != "optional" or x.get("suggestion") or not any(same(x, n) for n in taste)]
        stats["praised_left_alone"] = stats.get("praised_left_alone", 0) + len(taste)
    faults = [n for n in (*(result.get("weaknesses") or []), *result["line_comments"]) if n["priority"] != "optional" and not n.get("suggestion")]
    sound = [s for s in result.get("strengths") or [] if not any(same(s, n) for n in faults)]
    if sound:
        result["strengths"] = sound


MECHANICAL_RE = re.compile(r"\b(gramma\w+|spelling|misspel\w+|typos?|punctuation|apostrophes?|hyphens?|comma splices?|subject[- ]verb|agreement errors?|run-on|capitali[sz]\w+)\b", re.I)
SMALL_FIX_RE = re.compile(r"\b(change|correct|replace|fix|write|use|add|insert|put)\b[^.;]*['‘\"“]", re.I)


def content_first(result: dict, mode: dict, stats: dict) -> None:
    """The revision plan is about the essay, not about its spelling. A change that only mends an error goes when that paragraph has a correction
    (errors have a list of their own), and comes last when it has none."""
    if about_errors(mode["corrections"][1]):
        return

    def place(x: dict) -> tuple | None:
        return (x["quote_ref"]["start"], x["quote_ref"]["end"]) if x.get("quote_ref") else None

    def only_mends(problem: str, fix: str) -> bool:
        return bool(MECHANICAL_RE.search(problem) and (not fix or MECHANICAL_RE.search(fix) or SMALL_FIX_RE.search(fix)))
    fixes = {place(r): r["action"] for r in result["recommendations"] if place(r)}
    problems = {place(w): w["point"] for w in result["weaknesses"] if place(w)}
    listed = {c["quote_ref"]["paragraph"] for c in result.get("corrections") or []}
    for key in ("weaknesses", "recommendations"):
        content, errors = [], []
        for x in result[key]:
            problem, fix = (x["point"], fixes.get(place(x), "")) if key == "weaknesses" else (problems.get(place(x), x["action"]), x["action"])
            if not only_mends(problem, fix):
                content.append(x)
            elif not x.get("quote_ref") or x["quote_ref"]["paragraph"] not in listed:
                errors.append(x)
            else:
                stats["errors_left_to_corrections"] = stats.get("errors_left_to_corrections", 0) + 1
        result[key] = content + errors


def add_last_step(result: dict, mode: dict) -> None:
    """Three errors or more are a step of their own, the last one: a sentence that may still go needn't be corrected first."""
    n = len(result.get("corrections") or [])
    if n >= 3 and mode["corrections"][1] and not about_errors(mode["corrections"][1]):
        result["recommendations"].append({"priority": "important", "action": f"When you are happy with what the essay says, correct the {n} errors listed under Fixes. "
                                          "Then read it aloud once, slowly, to hear any others.", "rationale": "", "quote": "", "source_ids": [], "confidence": "high", "quote_ref": None})


def add_first_step(result: dict) -> None:
    """The summary ends with the first step of the revision plan, or says that there is none. The part that sums up can't see the plan, so it isn't asked for advice."""
    step = next(iter(result["recommendations"]), None)
    if step:
        what = step["action"][0].lower() + step["action"][1:] if step["action"][1:2].islower() else step["action"]
        result["verdict"] = f"{result['verdict']} {'If you change one thing' if step['priority'] == 'optional' else 'The change that matters most'}: {what}".strip()
    elif not result.get("uncertain") and all(c["priority"] == "optional" for c in result["line_comments"]):
        if result["readiness"]["level"] == "needs_revision":  # whoever judged couldn't see that the others found nothing that has to change
            result["readiness"]["level"] = "nearly_ready"
        elif result["readiness"]["level"] in ("nearly_ready", "ready"):
            nothing = "Apart from the errors listed under Fixes, nothing" if result["corrections"] else "Nothing"
            result["verdict"] = f"{result['verdict']} {nothing} in it has to change. Read it aloud once more, and ask someone who knows you whether it sounds like you.".strip()


def finish(report: ReviewReport, text: str, allowed: set[str], context: str, mode: dict, mechanics: list[dict], books: str = "") -> tuple[dict, dict]:
    """Every check a report goes through, in order. Used for the finished report and for notes shown early.
    books: the passages the model was given, as plain_words()."""
    result, stats = validate_report(report, text, allowed, context)
    tidy_report(result, mode, stats)
    sort_line_comments(result, mode, stats)
    slight_is_optional(result)
    one_note_per_passage(result, mode, stats)
    from .grounding import foreign_figure
    drop_borrowed(result, books, text, stats)
    drop_notes(result, lambda v: foreign_figure(v, text), stats, "figures_dropped")
    add_rule_corrections(result, text, mechanics, mode, stats)
    content_first(result, mode, stats)
    _cap(result, mode, stats)
    scores_follow_the_advice(result, stats)
    if result["readiness"]["explanation"] == VERDICT_FALLBACK and result["weaknesses"]:
        result["readiness"]["explanation"] = result["weaknesses"][0]["point"]  # checked, and it says what stands in the way
    return result, stats


MIXED_RE = re.compile(r"\b(but|though|although|however|yet|while|could|slightly|rather|instead|too|not|lacks?|lacking|without|needs?|fails?|never)\b|n['’]t\b", re.I)


def scores_follow_the_advice(result: dict, stats: dict) -> None:
    """Scores and advice may be written by parts that can't see each other. A high score with only praise for the very thing the advice wants changed
    would give the student two opposite answers. The advice has a quotation behind it, so the score takes its reason from there and goes down to 3:
    4 stands for "only minor revisions"."""
    def about(s: str) -> set[str]:
        return {_stem(w) for w in content_words(re.sub(r"\bP\d+\b", " ", s))}
    used: set[int] = set()
    for s in result.get("scores") or []:
        if s["score"] < 4 or MIXED_RE.search(s["rationale"]):
            continue
        praised = about(s["rationale"])
        for w in result.get("weaknesses") or []:
            p = (w.get("quote_ref") or {}).get("paragraph")
            if w["priority"] == "optional" or not re.search(rf"\bP{p}\b", s["rationale"]) or len(praised & about(f"{w['point']} {w['quote']}")) < 2:
                continue
            why = f"The same problem in P{p} holds this back." if id(w) in used else w["point"]
            used.add(id(w))
            for a in result.get("analyses") or []:
                if a["dimension"] == s["dimension"]:
                    a["score"], a["assessment"] = 3, why
            s.update(score=3, rationale=why, rubric=SCORE_RUBRIC[3])
            stats["scores_follow_advice"] = stats.get("scores_follow_advice", 0) + 1
            break


def drop_borrowed(result: dict, books: str, text: str, stats: dict) -> None:
    """Remove notes that repeat nine or more words in a row from a book: the advice must be MARGIN's own, and a passage may be from someone else's essay."""
    if books.strip():
        essay = plain_words(text)
        drop_notes(result, lambda v: copied_run(v, books) and not copied_run(v, essay), stats, "borrowed_dropped")


def drop_notes(result: dict, bad, stats: dict, counter: str) -> None:
    """Remove every note with a text in it, other than the student's own words, that `bad` says yes to."""
    for key in ("line_comments", "weaknesses", "recommendations", "strengths", "analyses", "scores"):
        items = result.get(key) or []
        keep = [x for x in items if not any(isinstance(v, str) and bad(v) for f, v in x.items() if f != "quote")]
        if len(keep) < len(items):
            result[key] = keep
            stats[counter] = stats.get(counter, 0) + len(items) - len(keep)


def add_rule_corrections(result: dict, text: str, mechanics: list[dict], mode: dict, stats: dict) -> None:
    """Add unambiguous mechanical fixes the model missed (would of, alot, missing apostrophes, compound numbers).

    These come from fixed patterns, not the model, and are marked source="rule" so the student can tell. They cost nothing, so the number that
    the model may write doesn't limit them. A `note` says that the fix is one of several good ones."""
    if not mode["corrections"][1]:
        return
    most = max(20, mode["corrections"][1])
    from .text_stats import paragraphs
    paras = paragraphs(text)
    have = [(c["quote_ref"]["start"], c["quote_ref"]["end"]) for c in result.get("corrections", []) if c.get("quote_ref")]
    added = 0
    # One of each kind of error first, then repeats.
    seen_kind: set[str] = set()
    firsts, repeats = [], []
    for mk in mechanics:
        (repeats if mk["issue"] in seen_kind else firsts).append(mk)
        seen_kind.add(mk["issue"])
    for mk in firsts + repeats:
        if not mk.get("fix") or mk.get("start") is None or len(result.get("corrections", [])) >= most:
            continue
        a, b = mk["start"], mk["end"]
        clash = [c for c in result.get("corrections", []) if c.get("quote_ref") and c["quote_ref"]["start"] < b and a < c["quote_ref"]["end"]]
        for c in clash:
            # Same span, different fix: the rule's fix is the unambiguous one ("their are" -> "there are", not "their is").
            if (c["quote_ref"]["start"], c["quote_ref"]["end"]) == (a, b) and c["corrected"].strip().lower() != mk["fix"].lower() and not mk.get("note"):
                c["corrected"], c["explanation"], c["source"] = mk["fix"], mk["issue"] + ".", "rule"
                stats["rule_corrections_overrode"] = stats.get("rule_corrections_overrode", 0) + 1
            elif text[a:b] in c["corrected"]:  # the model mended a longer passage and left this error in it
                c["corrected"] = c["corrected"].replace(text[a:b], mk["fix"])
                c["explanation"] = " ".join(filter(None, [c.get("explanation", "").strip().rstrip(".") + "." if c.get("explanation", "").strip() else "", mk["issue"] + "."]))
                stats["rule_corrections_merged"] = stats.get("rule_corrections_merged", 0) + 1
        if clash:
            continue
        para = next((i for i, p in enumerate(paras, 1) if p["start"] <= a < p["end"] + 1), None)
        result.setdefault("corrections", []).append({
            "quote": text[a:b], "corrected": mk["fix"], "explanation": mk.get("note") or mk["issue"] + ".", "source": "rule",
            "quote_ref": {"start": a, "end": b, "text": text[a:b], "paragraph": para}})
        have.append((a, b))
        added += 1
    if added:
        result["corrections"].sort(key=lambda c: c["quote_ref"]["start"])
        stats["rule_corrections_added"] = added


def _cap(result: dict, mode: dict, stats: dict) -> None:
    """Fewer, better notes: keep the most important, most certain items when the model returns more than asked."""
    order = {"critical": 0, "important": 1, "optional": 2}
    conf = {"high": 0, "medium": 1}
    limits = {"line_comments": mode["line_comments"][1], "weaknesses": 4, "strengths": 4, "recommendations": 5}
    for key, lim in limits.items():
        items = result.get(key) or []
        if len(items) > lim:
            keep = sorted(items, key=lambda x: (order.get(x.get("priority", "important"), 1), conf.get(x.get("confidence", "high"), 0)))[:lim]
            ids = {id(x) for x in keep}
            result[key] = [x for x in items if id(x) in ids]  # preserve reading order
            stats["capped"] = stats.get("capped", 0) + len(items) - lim


NOTHING_FOUND = SimpleNamespace(refs=[], principles=[], allowed=set(), books="", error=None, ms=0)


async def _look_up(retrieve, mode: str, essay, text: str) -> SimpleNamespace:
    """What the library has for this draft. Guidance is optional: a review must not fail because the library can't be reached."""
    if not retrieve:
        return NOTHING_FOUND
    t = time.perf_counter()
    try:
        refs, principles = await retrieve(mode, essay, text)
    except Exception as e:  # noqa: BLE001
        return SimpleNamespace(**vars(NOTHING_FOUND) | {"error": type(e).__name__, "ms": _ms(t)})
    return SimpleNamespace(refs=refs, principles=principles, allowed={x["id"] for x in (*refs, *principles)},
                           books=plain_words(" \n ".join(r["text"] for r in refs)), error=None, ms=_ms(t))


async def read_ahead(*, essay, text: str, mode: str, model: str, retrieve=None, wants: dict | None = None) -> None:
    """Have the model read the essay before the review is asked for. It answers nothing and nothing is stored; the model server keeps
    its place, so the review starts writing straight away. That works because the same essay always gives the same prompt."""
    lib = await _look_up(retrieve, mode, essay, text)
    system, user = build_prompts(mode=mode, essay=essay, text=text, stats=analyze(text, essay.word_limit), refs=lib.refs, principles=lib.principles, wants=wants)
    await get_provider().generate(system, user, model=model, options=_context_options(system, user) | {"num_predict": 1})


async def _together(*jobs):
    """Run the jobs at the same time. When one fails or the review is cancelled, the others stop too: nobody waits or pays for them."""
    tasks = [asyncio.ensure_future(j) for j in jobs]
    try:
        return await asyncio.gather(*tasks)
    finally:
        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


async def run_review(*, essay, text: str, mode: str, model: str, retrieve=None, cancel_event=None, progress=None, live=None, wants: dict | None = None) -> dict:
    """wants: what the student chose (wishes.py). progress: optional async callback(message). live: optional async callback(result so far), called as each verified note is finished."""
    if mode not in MODES:
        raise ReviewError(f"Unknown review mode '{mode}'")
    if not text.strip():
        raise ReviewError("The essay is empty.")
    timings: dict = {}
    t = time.perf_counter()
    stats = analyze(text, essay.word_limit)
    timings["text_stats_ms"] = _ms(t)
    m, provider = as_much_as_wanted(mode, MODES[mode], wants), get_provider()
    include_prompt = essay.essay_type == "supplemental" or bool(m.get("needs_prompt"))
    context = " ".join(filter(None, [essay.prompt, essay.institution and f"{essay.institution} (college)", getattr(essay, "intended_major", ""), getattr(essay, "context", ""),
                                     getattr(essay, "research_notes", "")]))
    in_parts = await asyncio.to_thread(getattr(provider, "in_parts", lambda: False))
    if in_parts and mode in KINDS:
        m = m | {"line_comments": (0, sum((m.get("kinds") or KINDS[mode]).values()))}
    if in_parts and 0 < m["corrections"][1] < 10:  # a hosted model can list more errors in the same time
        m = m | {"corrections": (0, 10)}
    library = asyncio.ensure_future(_look_up(retrieve, mode, essay, text))

    def check(report: ReviewReport) -> tuple[dict, dict]:
        lib = library.result() if library.done() and not library.cancelled() else NOTHING_FOUND
        result, checked = finish(report, text, lib.allowed, context, m, stats.get("mechanics", []), lib.books)
        if "english_variant" in (wants or {}):  # the student's own spelling, or either of the two, is right
            kept = [c for c in result["corrections"] if not only_the_other_spelling(c["quote"], c["corrected"])]
            result["corrections"], checked["spellings_kept"] = kept, len(result["corrections"]) - len(kept)
        return result, checked
    notes = None
    if live:  # fixed-rule fixes (missing apostrophes, "alot") need no model, so they are there at once
        first = check(ReviewReport.model_validate(BLANK))[0]
        first = {k: first.get(k) or [] for k in SHOWN}
        if first["corrections"]:
            await live(first | {"partial": True})
        notes = LiveNotes(live, lambda report: check(report)[0], text, first)
    tell = _progress_reporter(progress, m) if progress else None
    calls, missing = [], []

    async def write(system: str, user: str, schema: dict, part: str = "", limit: dict | None = None) -> dict:
        """One answer of the model, asked for a second time if it can't be used."""
        again = {"temperature": 0.1}
        for attempt in range(2):
            kw = {"on_progress": partial(tell, part, attempt)} if tell else {}
            if notes:
                kw["on_text"] = partial(notes, part=part)
            res = await provider.generate(system, user, model=model, json_schema=schema, cancel_event=cancel_event,
                                          options=_context_options(system, user) | (limit or {}) | (again if attempt else {}), **kw)
            calls.append((part, res))
            try:
                return _usable(res, schema["properties"])
            except (ReviewError, ValidationError, json.JSONDecodeError) as e:
                error = e
            if attempt == 0:
                if "cut off" in str(error):
                    user += "\nBe brief: use the minimum number of items and one sentence per field."
                if "halfway" in str(error):
                    again = {"temperature": 0.6}  # almost the same words would end in the same place
                if notes:
                    await notes.forget(part)
                if progress:
                    await progress("The model's output didn't pass checks; retrying once")
        raise ReviewError("The model didn't produce a valid report after two attempts (" + _describe_error(error) +
                          "). Nothing was saved as a result and this review isn't counted against your quota. Your essay is unchanged; you can run the review again.")

    async def write_part(job: str) -> dict:
        lib = await asyncio.shield(library) if job in FROM_LIBRARY else NOTHING_FOUND  # the others can begin at once
        shape = part_schemas(mode, m, include_prompt, bool(lib.allowed))[job]
        ask = build_part(job, shape, mode=mode, essay=essay, text=text, stats=stats, refs=lib.refs, principles=lib.principles, wants=wants)
        try:
            return await write(*ask, shape, job, {"num_predict": 2 * expected_output_tokens(m)})
        except (ReviewError, LLMUnavailable):
            if job in NEEDED:
                raise
            missing.append(job)
            if notes:
                await notes.forget(job)
            return {}

    if progress:
        await progress("Reading your essay" if in_parts or not retrieve else "Retrieving relevant writing guidance")
    t = time.perf_counter()
    if in_parts:
        jobs = list(part_schemas(mode, m, include_prompt))
        *written, lib = await _together(*map(write_part, jobs), library)
        report = together(dict(zip(jobs, written)))
    else:
        lib = await library
        if progress and retrieve:
            await progress("Reading your essay")
        t = time.perf_counter()
        system, user = build_prompts(mode=mode, essay=essay, text=text, stats=stats, refs=lib.refs, principles=lib.principles, wants=wants)
        report = await write(system, user, ollama_schema(m, include_prompt, bool(lib.allowed)))
    report = ReviewReport.model_validate(report)
    timings["writing_ms"] = _ms(t)
    timings["llm_calls"] = [_call_timing(res) | ({"part": part} if part else {}) for part, res in calls]
    t = time.perf_counter()
    result, vstats = check(report)
    if in_parts:
        add_first_step(result)
    add_last_step(result, m)
    timings["validation_ms"], timings["retrieval_ms"] = _ms(t), lib.ms
    vstats["timings"] = timings
    if missing:
        vstats["missing"] = [PART_NAMES[j] for j in jobs if j in missing]
    if lib.error:
        vstats["retrieval_error"] = lib.error
    from .prompts import detect_injection
    inj = detect_injection(text)
    if inj:
        vstats["injection_phrases_detected"] = inj
        result.setdefault("needs_verification", []).append(
            "Your essay contains wording that looks like instructions to an AI (" + "; ".join(inj[:2]) + "). It was treated as essay text. If it's unintentional, remove it.")
    for name in other_colleges(text, essay.institution or ""):
        result.setdefault("needs_verification", []).append(f"Your essay mentions {name}, but it is set up for {essay.institution}. Check that you meant to name {name} here.")
    return {"result": result, "stats": stats, "validation": vstats,
            "sources": [{k: r[k] for k in r if k != "text"} | {"excerpt": r["text"][:300]} for r in lib.refs] + lib.principles,
            "model": calls[-1][1].model, "prompt_tokens": sum(c.prompt_tokens or 0 for _, c in calls), "output_tokens": sum(c.output_tokens or 0 for _, c in calls),
            "duration_ms": timings["writing_ms"]}


__all__ = ["run_review", "ReviewError", "LLMUnavailable", "validate_report", "is_generic"]
