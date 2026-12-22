"""What became of the passages marked in an earlier review, now that the essay has gone on.

Two versions of an essay are compared word by word. No model is asked, so this can say for certain which passages were changed and what stands there
now. It doesn't say that a changed passage is a better one: that is for the next review, and for the student."""
import re
from bisect import bisect_left, bisect_right
from difflib import SequenceMatcher

from .text_stats import sentences

IN_A_ROW = 3  # words that both versions have one after the other: fewer ("and I was") turn up anywhere, so they prove nothing about a place
ANYWHERE = 4  # words: a passage this long is recognised wherever it was moved to; a shorter one only where it was
LONGEST = 90  # words: a longer stretch is a new part of the essay, not another wording of one passage
PLAIN = str.maketrans("’‘“”—–", "''\"\"--")


def _flat(text: str, spaces: bool = True) -> tuple[str, list[int]]:
    """The text with plain quotation marks and dashes and one blank for any white space, and where each of its characters was."""
    chars, at = [], []
    for i, c in enumerate(text.translate(PLAIN)):
        if spaces and c.isspace():
            if chars and chars[-1] == " ":
                continue
            c = " "
        chars.append(c)
        at.append(i)
    return "".join(chars), at


def _find(text: str, passage: str, spaces: bool = True) -> tuple[int, int] | None:
    """Where the passage stands in the text, letter for letter and as whole words."""
    (t, at), p = _flat(text, spaces), _flat(passage, spaces)[0].strip()
    if not p:
        return None
    m = re.search((r"(?<!\w)" if p[0].isalnum() else "") + re.escape(p) + (r"(?!\w)" if p[-1].isalnum() else ""), t)
    return (at[m.start()], at[m.end() - 1] + 1) if m else None


class Versions:
    """An earlier and a later text of the same essay, side by side."""

    def __init__(self, old: str, new: str):
        self.old, self.new = old, new
        self.a, self.b = ([(m.start(), m.end()) for m in re.finditer(r"\S+", t)] for t in (old, new))
        self.old_sentences, self.new_sentences = sentences(old), sentences(new)
        key = lambda t, words: [re.sub(r"^\W+|\W+$", "", t[s:e].translate(PLAIN)).lower() or t[s:e] for s, e in words]  # noqa: E731
        self.shared = SequenceMatcher(None, key(old, self.a), key(new, self.b), autojunk=False).get_matching_blocks()[:-1]

    @staticmethod
    def _words(words: list[tuple[int, int]], start: int, end: int) -> tuple[int, int]:
        """Which words lie in this stretch of text: from the first up to, but not including, the second number."""
        return bisect_right([e for _, e in words], start), bisect_left([s for s, _ in words], end)

    @staticmethod
    def _whole(of: list[dict], start: int, end: int) -> tuple[int, int] | None:
        """The sentences this stretch of text touches."""
        hit = [s for s in of if s["start"] < end and start < s["end"]]
        return (hit[0]["start"], hit[-1]["end"]) if hit else None

    def place(self, start: int, end: int) -> tuple[int, int] | None:
        """The sentences of the later text that stand where old[start:end] stood. None if nothing took its place."""
        start, end = self._whole(self.old_sentences, start, end) or (start, end)
        first, last = self._words(self.a, start, end)
        lo, hi = 0, len(self.b)  # what is left of the later text between the nearest words that both versions share
        for i, j, n in self.shared:
            if n < IN_A_ROW:
                continue
            if i < first:
                lo = j + min(n, first - i)
            if i + n > last:
                hi = j + max(0, last - i)
                break
        # Some of the words may still be there. Then the place is where they are, even if the sentences around it were rewritten too.
        kept = [(j + max(0, first - i), j + min(n, last - i)) for i, j, n in self.shared if i < last and i + n > first]
        if kept and sum(y - x for x, y in kept) >= 0.4 * (last - first):
            lo, hi = max(lo, kept[0][0]), min(hi, kept[-1][1])
        return self._whole(self.new_sentences, self.b[lo][0], self.b[hi - 1][1]) if lo < hi else None

    def fate(self, start: int, end: int, exact: bool = False) -> tuple[str, tuple[int, int] | None]:
        """"same", "changed" or "cut", and where to look in the later text. `exact`: a second blank counts as a change too (small errors)."""
        passage, now = self.old[start:end], self.place(start, end)
        if now and (at := _find(self.new[now[0]:now[1]], passage, not exact)):
            return "same", (now[0] + at[0], now[0] + at[1])
        if len(passage.split()) >= ANYWHERE and (at := _find(self.new, passage)):
            return "same", at
        return ("changed", now) if now else ("cut", None)


def since(result: dict, old: str, new: str) -> list[dict]:
    """The notes of an earlier review in the order of the essay, and what became of the passage each one was about."""
    both, out = Versions(old, new), []
    steps = {(r["quote_ref"]["start"], r["quote_ref"]["end"]): r["action"] for r in result.get("recommendations") or [] if r.get("quote_ref")}
    for kind, key in (("issue", "weaknesses"), ("line", "line_comments"), ("fix", "corrections")):
        for n in result.get(key) or []:
            if not (ref := n.get("quote_ref")):
                continue  # about the essay as a whole: there is no passage to look for
            at = ref["start"], ref["end"]
            state, now = both.fate(*at, exact=kind == "fix")
            offered = n.get("corrected") if kind == "fix" else n.get("suggestion")
            text = new[now[0]:now[1]] if now else ""
            out.append({"kind": kind, "text": n.get("point") or n.get("comment") or n.get("observation") or n.get("explanation") or "", "priority": n.get("priority") or "important",
                        "step": steps.get(at, "") if kind == "issue" else "", "question": n.get("question") or "", "quote": old[at[0]:at[1]], "start": at[0], "end": at[1], "paragraph": ref.get("paragraph"),
                        "before": old[slice(*(both._whole(both.old_sentences, *at) or at))], "state": state,
                        "now": {"start": now[0], "end": now[1], "text": text if len(text.split()) <= LONGEST else ""} if now else None,
                        "used": bool(state == "changed" and offered and _find(text, offered))})
    return sorted(out, key=lambda n: n["start"])
