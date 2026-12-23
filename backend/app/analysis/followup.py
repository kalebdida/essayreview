"""A second look at one note, asked for by the student, instead of another whole review.

- check(): the passage has been rewritten. Does it do now what the note asked for?
- weave(): the student has answered the question of a note. How could that detail go into the passage?

Each is one short answer of the model with the whole essay in view. As in a review nothing is shown that misquotes the essay or adds to the student's
life; where nothing is left, MARGIN says so."""
import json
from difflib import SequenceMatcher

from pydantic import BaseModel, Field, ValidationError

from ..llm.registry import get_provider
from .engine import LEAK_RE, ReviewError, _context_options, _describe_error, _extract_json, _plain_labels, is_generic, normalize_suggestion, plain_words, repeats_rest, same_words
from .grounding import adds_unsupported_detail, content_words, forget, foreign_figure, invented_names, invented_referents, misquotes, strip_invented_examples, vocab
from .prompts import follow_up, strip_labels
from .schema import STR
from .text_stats import locate_quote, sentences

MOST = 700  # tokens: these answers have about 100
CHECK = {"type": "object", "properties": {"words": STR, "why": STR, "verdict": {"type": "string", "enum": ["solved", "better", "not_yet"]}, "next": STR},
         "required": ["words", "why", "verdict", "next"], "additionalProperties": False}
WEAVE = {"type": "object", "properties": {"instead": STR, "beside": STR}, "required": ["instead", "beside"], "additionalProperties": False}


class Checked(BaseModel):
    words: str = ""
    why: str
    verdict: str = Field(pattern="^(solved|better|not_yet)$")
    next: str = ""


class Woven(BaseModel):
    instead: str = ""
    beside: str = ""


def context_of(essay) -> str:
    """What else the student wrote about this essay: names in there are not invented."""
    return " ".join(filter(None, [essay.prompt, essay.institution and f"{essay.institution} (college)", essay.intended_major, essay.context, essay.research_notes]))


def sound(said: str, known: str, context: str, advice: bool = False) -> str:
    """What the model said, if it speaks only of things that are there, or "". `known`: everything the student has written about this passage.
    advice: a next step may put new wording in quotation marks if it is made of the student's own material."""
    said = _plain_labels(said.strip())
    wrong = [q for q in misquotes(said, known) if not advice or adds_unsupported_detail(q, "", known, context)[0]]
    if wrong or not said:
        return ""
    said, _ = strip_invented_examples(said, known, context)
    return "" if invented_names(said, known, context) or invented_referents(said, known, context) or foreign_figure(said, known) or LEAK_RE.search(said) else said


def _checked(a: Checked, new: str, known: str, context: str, passage: str, last: bool) -> dict | None:
    why = sound(a.why, known, context)
    # It has to speak of something in this passage. If the second answer doesn't either, it is still right, only less helpful.
    if not why or is_generic(why, passage) or not last and not vocab(" ".join(content_words(passage))) & vocab(why):
        return None
    at = locate_quote(new, strip_labels(a.words))
    step = "" if a.verdict == "solved" else sound(a.next, known, context, advice=True)
    return {"verdict": a.verdict, "why": why, "words": new[at[0]:at[1]] if at else "", "next": step}


def alike(a: str, b: str) -> bool:
    return SequenceMatcher(None, plain_words(a).split(), plain_words(b).split(), autojunk=False).ratio() >= 0.75


def alone(new: str, at: dict, text: str) -> str:
    """The version without the sentences around the passage: a model likes to write those again, sometimes with a word changed."""
    around, own = sentences(text), sentences(new)
    before, after = [s["text"] for s in around if s["end"] <= at["start"]][-3:], [s["text"] for s in around if s["start"] >= at["end"]][:3]
    while len(own) > 1 and any(alike(own[0]["text"], s) for s in before):
        own.pop(0)
    while len(own) > 1 and any(alike(own[-1]["text"], s) for s in after):
        own.pop()
    return new[own[0]["start"]:own[-1]["end"]] if own else ""


def _woven(a: Woven, at: dict, answer: str, text: str, context: str) -> list[str]:
    """The versions made of the essay and the answer alone, that use the answer, and that can stand where the passage stood."""
    quote, out = at["text"], []
    told = vocab(answer) - vocab(quote)
    for new in (a.instead, a.beside):
        new = alone(normalize_suggestion(strip_labels(new), quote), at, text)
        if (new and not same_words(new, quote) and not any(same_words(new, o) for o in out) and not LEAK_RE.search(new) and not repeats_rest(new, at, text)
                and not adds_unsupported_detail(new, f"{quote} {answer}", f"{text}\n{answer}", context)[0] and (not told or told & vocab(" ".join(content_words(new))))):
            out.append(new)
    return out


async def small_answer(prompt: tuple[str, str], schema: dict, shape, model: str, use):
    """The answer once it has passed `use`, asked for a second time if it hasn't. None if it never did."""
    async def anybody(_text):
        """Somebody is waiting, so a hosted model that doesn't begin is asked twice at the same time (hosted.generate)."""
    error = None
    for attempt in range(2):
        res = await get_provider().generate(*prompt, model=model, json_schema=schema, on_text=anybody,
                                            options=_context_options(*prompt) | {"num_predict": MOST} | ({"temperature": 0.6} if attempt else {}))
        try:
            if got := use(shape.model_validate(_extract_json(res.text)), last=attempt == 1):
                return got
            error = None
        except (ReviewError, ValidationError, json.JSONDecodeError) as e:
            error = e
    if error:
        raise ReviewError("The AI's answer couldn't be read (" + _describe_error(error) + "). Please try again.")
    return None


async def check(*, essay, model: str, text: str, note: dict, passage: str, wants: dict | None = None) -> dict:
    """`note`: an entry of progress.since(), the passage rewritten; `text`: the draft as it is now; `passage`: what stands there."""
    context = context_of(essay)
    said = [f"Where: P{note['paragraph']}" if note["paragraph"] else "Where: see the passage", f"The passage at that time: \"{note['before']}\"", f"What was wrong: {note['text']}",
            *([f"What to do: {note['step']}"] if note["step"] else []), *([f"Question asked: {note['question']}"] if note["question"] else [])]
    known = "\n".join([text, note["before"], note["text"], note["step"], note["question"]])
    try:
        got = await small_answer(follow_up("check", essay=essay, text=text, note=said, own={"new_version": passage}, wants=wants), CHECK, Checked, model,
                         lambda a, last: _checked(a, text, known, context, passage, last))
    finally:
        forget()
    if not got:
        raise ReviewError("MARGIN's answer didn't pass its own checks, so it isn't shown. Read the passage aloud next to the note: does it do what the note asked for?")
    if got["verdict"] != "solved" and not got["next"]:
        got["next"] = note["step"] or note["question"]  # what the review said still stands
    return got


async def weave(*, essay, model: str, text: str, at: dict, question: str, answer: str) -> list[str]:
    """`at`: the passage in the draft: start, end, text and paragraph. An empty list means that every version added something the student didn't say."""
    said = [f"Where: P{at['paragraph']}" if at.get("paragraph") else "Where: see the passage", f"The passage: \"{at['text']}\"", f"The question: {question}"]
    context = context_of(essay)
    try:
        return await small_answer(follow_up("weave", essay=essay, text=text, note=said, own={"answer": answer}), WEAVE, Woven, model,
                          lambda a, last: _woven(a, at, answer, text, context)) or []
    finally:
        forget()
