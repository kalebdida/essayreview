"""Deterministic, model-free text analysis. These facts ground the LLM and are shown to students directly.
Every finding carries character offsets into the exact text that was analysed."""
import html
import math
import re
from collections import Counter

from .splices import comma_splices

WORD_RE = re.compile(r"[A-Za-z0-9\u00C0-\u024F]+(?:['’\-][A-Za-z0-9\u00C0-\u024F]+)*")
STOPWORDS = set("""a an the and or but if then so of to in on at by for with from as is are was were be been being am i me my mine we
our you your he she it its they them their this that these those there here not no do did does done have has had having
can could would should will shall may might must just than too very into out up down over under about after before
again what which who whom when where why how all any each few more most other some such only own same both also
s t don isn wasn didn doesn because while through during between until against off once further".split()""".split())

# Curated overused phrases. Flagged as "often generic", never as errors; context decides.
CLICHES = [
    "ever since i was young", "ever since i was a child", "from a young age", "changed my life", "changed my perspective",
    "make a difference", "make the world a better place", "think outside the box", "outside my comfort zone",
    "out of my comfort zone", "step out of my comfort zone", "in today's society", "in today's world", "webster's dictionary",
    "dictionary defines", "at the end of the day", "taught me the value of", "taught me the importance of",
    "never give up", "hard work pays off", "everything happens for a reason", "follow my dreams", "follow my passion",
    "passion for helping", "i have always been passionate", "i realized that", "little did i know", "the rest is history",
    "a whole new world", "i learned so much", "it was a learning experience", "blood, sweat, and tears", "the light at the end of the tunnel",
    "only time will tell", "push myself to the limit", "achieve my goals", "become the best version of myself",
    "it is important to", "as long as i can remember", "global perspective", "broadened my horizons", "opened my eyes", "anything is possible", "failure is part of success", "believe in myself", "found my voice", "finding my voice", "leverage my education", "blessing in disguise", "stepping stone", "since the dawn of time", "throughout history", "i want to help people",
]
INTENSIFIERS = ["very", "really", "extremely", "truly", "incredibly", "absolutely", "totally", "basically", "actually", "literally", "just", "quite"]
ABBREV = re.compile(r"\b(?:Mr|Mrs|Ms|Dr|Prof|St|Jr|Sr|vs|etc|e\.g|i\.e|U\.S|Mt)\.$", re.I)


def word_count(text: str) -> int:
    return len(WORD_RE.findall(text or ""))


def html_to_text(content_html: str) -> str:
    """Convert editor HTML to plain text with paragraph breaks preserved."""
    if not content_html:
        return ""
    t = re.sub(r"(?i)<br\s*/?>", "\n", content_html)
    t = re.sub(r"(?i)</(p|h[1-6]|li|blockquote|div)>", "\n\n", t)
    t = re.sub(r"<[^>]+>", "", t)
    t = html.unescape(t).replace("\u00a0", " ")
    t = re.sub(r"[ \t]+\n", "\n", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


def paragraphs(text: str) -> list[dict]:
    """Paragraphs are separated by blank lines; text pasted with single line breaks and no blank lines
    treats each line as a paragraph (otherwise a whole essay would count as one paragraph)."""
    out = []
    pattern = r"[^\n]+" if not re.search(r"\n\s*\n", text) else r"[^\n]+(?:\n(?!\s*\n)[^\n]+)*"
    for m in re.finditer(pattern, text):
        if m.group().strip():
            out.append({"start": m.start(), "end": m.end(), "text": m.group(), "words": word_count(m.group())})
    return out


def sentences(text: str) -> list[dict]:
    out, start = [], 0
    for m in re.finditer(r"[.!?]+[\"'”’)]*(?=\s+|$)|\n\s*\n", text):
        seg = text[start:m.end()]
        if ABBREV.search(seg.strip()) and not m.group().startswith("\n"):
            continue
        if seg.strip():
            lead = len(seg) - len(seg.lstrip())
            out.append({"start": start + lead, "end": m.end(), "text": seg.strip()})
        start = m.end()
    if text[start:].strip():
        seg = text[start:]
        lead = len(seg) - len(seg.lstrip())
        out.append({"start": start + lead, "end": len(text.rstrip()), "text": seg.strip()})
    for s in out:
        s["words"] = word_count(s["text"])
    return [s for s in out if s["words"] > 0]


def _syllables(word: str) -> int:
    w = word.lower()
    groups = re.findall(r"[aeiouy]+", w)
    n = len(groups) - (1 if w.endswith("e") and len(groups) > 1 else 0)
    return max(1, n)


def _find_all(text: str, phrase: str) -> list[tuple[int, int]]:
    return [(m.start(), m.end()) for m in re.finditer(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", text, re.I)]


_CONTRACTIONS = {"wasnt": "wasn't", "isnt": "isn't", "dont": "don't", "doesnt": "doesn't", "didnt": "didn't", "cant": "can't",
                 "couldnt": "couldn't", "wouldnt": "wouldn't", "shouldnt": "shouldn't", "wont": "won't", "arent": "aren't",
                 "werent": "weren't", "havent": "haven't", "hasnt": "hasn't", "hadnt": "hadn't", "ive": "I've", "youre": "you're",
                 "theyre": "they're"}
# High-precision patterns only: each is shown to the student and the model as a flag to verify, never applied automatically.
def _keep_case(src: str, dst: str) -> str:
    return dst[0].upper() + dst[1:] if src[:1].isupper() else dst


def rule_fix(found: str) -> str | None:
    """The fix for an unambiguous mechanical error, or None when the right fix depends on meaning ('its a' may be fine)."""
    low = found.lower()
    if m := re.fullmatch(r"(would|could|should|must|might) of", low):
        return _keep_case(found, f"{m.group(1)} have")
    if m := re.fullmatch(r"their (is|are|was|were)", low):
        return _keep_case(found, f"there {m.group(1)}")
    if low in _CONTRACTIONS and low not in ("cant", "wont"):  # "cant" and "wont" are also words
        return _keep_case(found, _CONTRACTIONS[low])
    if re.fullmatch(r"(twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety) (one|two|three|four|five|six|seven|eight|nine)", low):
        return found.replace(" ", "-")
    if low == "alot":
        return _keep_case(found, "a lot")
    return None


SPLICE = "A comma joins two full sentences here. A full stop is one way to part them; a semicolon or a word such as and, because or so also works. Keep the comma only if you want the rush."
COMMON_ERRORS = [
    (r"\b(would|could|should|must|might) of\b", lambda m: f"'{m.group(1)} of' should be '{m.group(1)} have'"),
    (r"\btheir (is|are|was|were)\b", "'their' where 'there' is meant"),
    (r"\b(" + "|".join(_CONTRACTIONS) + r")\b", lambda m: f"Missing apostrophe ({_CONTRACTIONS[m.group(1).lower()]})"),
    (r"\bits (a|an|been|got|not|going|gonna)\b", "'its' where 'it's' (it is / it has) may be meant"),
    (r"\b(twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety) (one|two|three|four|five|six|seven|eight|nine)\b", "Compound number needs a hyphen"),
    (r"\balot\b", "'alot' should be 'a lot'"),
]


def analyze(text: str, word_limit: int | None = None) -> dict:
    words = WORD_RE.findall(text)
    wc = len(words)
    sents = sentences(text)
    paras = paragraphs(text)
    lens = [s["words"] for s in sents] or [0]
    mean = sum(lens) / len(lens)
    sd = math.sqrt(sum((x - mean) ** 2 for x in lens) / len(lens)) if lens else 0
    syl = sum(_syllables(w) for w in words)
    flesch = round(206.835 - 1.015 * (wc / max(1, len(sents))) - 84.6 * (syl / max(1, wc)), 1) if wc else None

    lower = [w.lower() for w in words]
    content = Counter(w for w in lower if w not in STOPWORDS and len(w) > 3)
    threshold = 3 if wc < 400 else 4
    repeated_words = [{"word": w, "count": c} for w, c in content.most_common(15) if c >= threshold]

    trigrams = Counter(" ".join(lower[i:i + 3]) for i in range(len(lower) - 2))
    repeated_phrases = [{"phrase": p, "count": c} for p, c in trigrams.most_common(30)
                        if c >= 2 and not all(t in STOPWORDS for t in p.split())][:10]

    cliches = []
    for ph in CLICHES:
        for a, b in _find_all(text, ph):
            cliches.append({"phrase": text[a:b], "start": a, "end": b})

    intens = Counter()
    for w in lower:
        if w in INTENSIFIERS:
            intens[w] += 1

    passive = []
    for m in re.finditer(r"\b(am|is|are|was|were|be|been|being)\s+(\w+ed|written|given|taken|made|known|seen|shown|told|chosen|done|built|taught|held|found)\b", text, re.I):
        passive.append({"text": m.group(), "start": m.start(), "end": m.end()})

    mechanics = []
    for m in re.finditer(r"\b(\w+)\s+\1\b", text, re.I):
        if m.group(1).lower() not in {"had", "that", "very"}:
            mechanics.append({"issue": "Repeated word", "text": m.group(), "start": m.start(), "end": m.end()})
    for m in re.finditer(r"(?<=\S)  +(?=\S)", text):
        mechanics.append({"issue": "Double space", "text": m.group(), "start": m.start(), "end": m.end()})
    for m in re.finditer(r"(?<![\w'’])i(?![\w'’])", text):
        mechanics.append({"issue": "Lowercase 'i' as a pronoun", "text": "i", "start": m.start(), "end": m.end()})
    for m in re.finditer(r"\s+[,.;:!?](?!\.)", text):
        mechanics.append({"issue": "Space before punctuation", "text": m.group(), "start": m.start(), "end": m.end()})
    for m in re.finditer(r"[.!?]\s+([a-z])", text):
        mechanics.append({"issue": "Sentence may not start with a capital letter", "text": m.group(), "start": m.start(), "end": m.end()})
    for pat, issue in COMMON_ERRORS:
        for m in re.finditer(pat, text, re.I):
            item = {"issue": issue(m) if callable(issue) else issue, "text": m.group(), "start": m.start(), "end": m.end()}
            fix = rule_fix(m.group())
            if fix:
                item["fix"] = fix
            mechanics.append(item)
    mechanics += [{"issue": "A comma joins two full sentences", "note": SPLICE} | s for s in comma_splices(sents)]
    if text.count('"') % 2:
        mechanics.append({"issue": "Unbalanced straight double quotes", "text": '"', "start": None, "end": None})

    longest = sorted(sents, key=lambda s: -s["words"])[:3]
    openers = Counter((WORD_RE.findall(s["text"]) or [""])[0].lower() for s in sents)
    repeated_openers = [{"word": w, "count": c} for w, c in openers.most_common(5) if c >= 3 and w]

    limit_status = None
    if word_limit:
        limit_status = {"limit": word_limit, "count": wc, "over_by": max(0, wc - word_limit),
                        "state": "over" if wc > word_limit else ("near" if wc >= 0.9 * word_limit else "under")}

    return {
        "word_count": wc, "character_count": len(text), "sentence_count": len(sents), "paragraph_count": len(paras),
        "avg_sentence_length": round(mean, 1), "sentence_length_sd": round(sd, 1),
        "flesch_reading_ease": flesch, "longest_sentences": [{"text": s["text"], "words": s["words"], "start": s["start"], "end": s["end"]} for s in longest],
        "paragraph_lengths": [p["words"] for p in paras], "repeated_words": repeated_words, "repeated_phrases": repeated_phrases,
        "repeated_sentence_openers": repeated_openers, "cliches": cliches,
        "intensifiers": [{"word": w, "count": c} for w, c in intens.most_common()], "possible_passive": passive[:15],
        "mechanics": mechanics[:40], "word_limit": limit_status,
    }


def _norm(s: str) -> str:
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("—", "-").replace("–", "-")
    return re.sub(r"\s+", " ", s).strip()


WRAPPERS = {("'", "'"), ("‘", "’"), ('"', '"'), ("“", "”"), ("`", "`"), ("«", "»")}


def unwrap(s: str) -> str:
    """Remove one pair of quotation marks around the whole string. Some models write every quote as "'The drawer…'"."""
    s = (s or "").strip()
    return s[1:-1].strip() if len(s) > 2 and (s[0], s[-1]) in WRAPPERS else s


def locate_quote(text: str, quote: str) -> tuple[int, int] | None:
    """Return exact offsets of quote in text, tolerating whitespace / curly-quote differences. None if not present."""
    if not quote or len(quote.strip()) < 3:
        return None
    return _find(text, quote.strip().strip('"').strip("“”").strip()) or \
        (_find(text, unwrap(quote)) if unwrap(quote) != quote.strip() else None)


def _find(text: str, q: str) -> tuple[int, int] | None:
    if len(q) < 3:
        return None
    i = text.find(q)
    if i >= 0:
        return i, i + len(q)
    # normalised search with index mapping
    norm_chars, mapping = [], []
    prev_space = False
    for idx, ch in enumerate(text):
        c = _norm(ch) if ch not in " \t\n\r" else " "
        if c == " ":
            if prev_space:
                continue
            prev_space = True
        else:
            prev_space = False
        for cc in (c or " "):
            norm_chars.append(cc)
            mapping.append(idx)
    nt = "".join(norm_chars).lower()
    nq = _norm(q).lower()
    j = nt.find(nq)
    if j < 0:
        # allow trailing ellipsis / punctuation differences
        nq2 = nq.rstrip(".…,;:!? ")
        if len(nq2) >= 12:
            j = nt.find(nq2)
            nq = nq2
    if j < 0:
        return None
    return mapping[j], mapping[min(j + len(nq) - 1, len(mapping) - 1)] + 1
