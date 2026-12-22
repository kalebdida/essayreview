"""Show notes while the report is still being written.

The model writes one long JSON object. finished_part() returns the part that is already complete, and LiveNotes runs
it through the same checks as the final report, so nothing unverified is ever shown early."""
import json
import re

from pydantic import ValidationError

from .schema import ReviewReport
from .text_stats import locate_quote

SHOWN = ("line_comments", "corrections", "strengths", "weaknesses", "recommendations")


def finished_part(raw: str) -> dict:
    """The complete entries of a JSON object that is still being written. An entry half-way through is left out."""
    stack: list[str] = []
    in_string = escaped = False
    cut, closing = 0, ""
    for i, ch in enumerate(raw):
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
        elif ch == '"':
            in_string = True
        elif ch in "{[":
            stack.append("}" if ch == "{" else "]")
        elif ch in "}]":
            if not stack or stack.pop() != ch:
                return {}
            if len(stack) <= 2:  # a whole note, or a whole section, just ended
                cut, closing = i + 1, "".join(reversed(stack))
    if not cut:
        return {}
    try:
        data = json.loads(raw[:cut] + closing)
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


_STR = r'("(?:[^"\\]|\\.)*")'
STARTED_RE = re.compile(r'\{\s*"quote"\s*:\s*' + _STR + r'\s*,\s*"problem"\s*:\s*' + _STR + r'\s*,\s*"priority"\s*:\s*' + _STR + r'[^{}]*$')


def started_change(raw: str) -> dict | None:
    """The problem being written now, once its passage, problem and priority are finished. Its fix follows a few seconds later."""
    m = STARTED_RE.search(raw, max(0, raw.rfind("{")))
    if not m or '"changes"' not in raw[:m.start()]:
        return None
    return {"quote": json.loads(m.group(1)), "problem": json.loads(m.group(2)), "priority": json.loads(m.group(3)), "fix": ""}


QUOTE_RE = re.compile(r'"quote"\s*:\s*("(?:[^"\\]|\\.)*")')


def passage_in_hand(raw: str, text: str) -> dict | None:
    """Where in the essay the note being written right now points: the last passage the model copied."""
    last = None
    for last in QUOTE_RE.finditer(raw):
        pass
    try:
        loc = locate_quote(text, json.loads(last.group(1))) if last else None
    except json.JSONDecodeError:
        loc = None
    return {"start": loc[0], "end": loc[1]} if loc else None


class LiveNotes:
    """Publishes the verified notes each time another one is finished, and the passage being read in between."""

    def __init__(self, publish, check, text: str = "", notes: dict | None = None):
        self.publish, self.check, self.text = publish, check, text  # check(report) -> the validated result, as in the final report
        self.count, self.notes, self.focus = (0, False), notes or {k: [] for k in SHOWN}, None

    async def __call__(self, raw: str) -> None:
        data, focus = finished_part(raw), passage_in_hand(raw, self.text)
        started = started_change(raw)
        count = (sum(len(data.get(k) or []) for k in (*SHOWN, "changes")), started is not None)
        if count != self.count:
            self.count = count
            if started:
                data["changes"] = [*(data.get("changes") or []), started]
            data = {k: data[k] for k in (*SHOWN, "changes") if data.get(k)} | {"verdict": "", "readiness": {"level": "needs_revision", "explanation": ""}}
            try:
                result = self.check(ReviewReport.model_validate(data))
                self.notes = {k: result.get(k) or [] for k in SHOWN}
            except (ValidationError, ValueError, KeyError):
                return  # the finished report goes through the full error handling; a preview is only skipped
        elif focus == self.focus:
            return
        self.focus = focus
        await self.publish(self.notes | {"focus": focus, "partial": True})
