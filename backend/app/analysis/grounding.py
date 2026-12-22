"""Grounding checks that stop the reviewer from putting words, facts, or experiences into the student's essay.

The model is asked not to invent details, but a request is not a guarantee. Everything here runs after generation
and is deterministic, so its behaviour can be tested without a model:

- new_details(): what a proposed rewrite adds that the essay never said (names, numbers, dialogue, content words).
- correction_is_minimal(): a "correction" must fix an error, not rewrite the sentence.
- inner_quotes(): passages a comment claims to quote from the essay.
- invented_names(): capitalised names in commentary that appear nowhere in the essay, prompt, or metadata.
- paragraph_refs(): [P#] references, so out-of-range or mismatched paragraph numbers can be corrected or flagged.

These are heuristics. They are tuned to be conservative: when a rewrite looks like it adds the student's
experiences for them, the rewrite is withheld and the student is asked for the real detail instead."""
import re
from functools import lru_cache
from difflib import SequenceMatcher

from .text_stats import locate_quote

WORD_RE = re.compile(r"[A-Za-z][A-Za-z'’-]*")
STOP = set("""a about above after again against all also am an and any are as at be because been before being below between both but by
can could did do does doing down during each even ever every few for from further had has have having he her here hers herself him himself his how
i if in into is it its itself just let like made make many may me might more most much must my myself no nor not now of off often on once only or
other our ours ourselves out over own really same she should so some still such than that the their theirs them themselves then there these they
this those through to too under until up upon us very was we were what when where which while who whom why will with would yet you your yours
yourself yourselves one ones thing things way get got go going went come came say said see saw know knew think thought feel felt want wanted
something someone anything everything nothing time times day days""".split())
NUM_WORDS = set("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen "
                "twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million first second third".split())
DIGIT_RE = re.compile(r"\d+(?:[.,:]\d+)*")
QUOTED_RE = re.compile(r"[\"“”]([^\"“”]{3,})[\"“”]|(?<![A-Za-z])['‘]([^'‘’]{3,}?)['’](?![A-Za-z])")
PARA_REF_RE = re.compile(r"\[?\bP(\d{1,2})\b\]?")
# Words that introduce text the reviewer is proposing rather than quoting.
PROPOSAL_RE = re.compile(r"(\bwith|\bto|\bas|\btry|\btrying|\binstead|\blike|such as|e\.g\.|for example|\bperhaps|\bmaybe|\bcould|\bmight|"
                         r"(could|might|should|would|try|instead|then)\s+(write|say|end|open|start)( with| on)?|something like|\bversion|\brewrite|\breplace|\bsuch)\W*$", re.I)
COMMON_CAPS = set("""I I'm I've I'd I'll The A An In On At For But And Or If When While After Before Then This That These Those It Its My Your
Our Their His Her We You They He She Consider Try Instead Also Even Still So Yet Because Although Though However Here There What Why How Where
Who Which Paragraph Opening Ending Conclusion Introduction Essay Readers Reader Admissions Officer Officers Common App Application English
Monday Tuesday Wednesday Thursday Friday Saturday Sunday January February March April May June July August September October November December
Mr Mrs Ms Dr P1 P2 P3 P4 P5 P6 P7 P8 P9 P10 Note Notes Show Tell Replace Rewrite Cut Add Remove Move Keep Use Let Make Start End Open Close
Sentence Sentences Line Lines Word Words Phrase Phrases Paragraphs Body Hook Title Prompt Draft Verb Verbs Noun Nouns Tone Voice Detail Details
Example Examples Overall Both Each Every Some Many One Two Three First Second Third Last Finally Later Now Today Grammar Structure Reflection""".split())


@lru_cache(maxsize=20_000)  # single words, asked for tens of thousands of times in one review
def _stem(w: str) -> str:
    """The same root for "nurse" and "nurses", "library" and "libraries", "hope", "hoped" and "hoping"."""
    w = w.lower().replace("’", "'")
    w = re.sub(r"'s$", "", w)
    if len(w) > 4 and w.endswith(("ies", "ied")):
        w = w[:-3] + "y"
    elif len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        w = w[:-1]
    for suf in ("ingly", "edly", "ing", "ed", "ly"):
        if len(w) > len(suf) + 2 and w.endswith(suf):
            w = w[: -len(suf)]
            break
    return w[:-1] if len(w) > 3 and w.endswith("e") else w


@lru_cache(maxsize=64)
def _vocab(text: str) -> frozenset[str]:
    return frozenset(_stem(w) for w in WORD_RE.findall(text))


def vocab(text: str) -> frozenset[str]:
    return _vocab(text or "")


def forget() -> None:
    """Every note is checked against the same draft, so what was found in it is remembered (lru_cache). Called at the end of every review:
    nothing of a draft stays in memory."""
    for f in (_vocab, _numbers, _mentioned, copied_run):
        f.cache_clear()


def plain_words(text: str) -> str:
    """The words alone, in lower case with one space around each: the form copied_run() looks through."""
    return " " + " ".join(re.findall(r"[a-z0-9']+", text.lower().replace("’", "'"))) + " "


@lru_cache(maxsize=256)
def copied_run(text: str, source: str, n: int = 9) -> bool:
    """Whether `n` words in a row are also in `source`, which has to be given as plain_words()."""
    w = plain_words(text).split()
    return any(f" {' '.join(w[i:i + n])} " in source for i in range(len(w) - n + 1))


def content_words(text: str) -> list[str]:
    return [w for w in WORD_RE.findall(text or "") if len(w) >= 3 and w.lower() not in STOP]


@lru_cache(maxsize=64)
def _numbers(text: str) -> frozenset[str]:
    s = {n.strip(".,:") for n in DIGIT_RE.findall(text or "")}
    return frozenset(s | {w.lower() for w in WORD_RE.findall(text or "") if w.lower() in NUM_WORDS})


FIGURE_RE = re.compile(r"\b\d+(?:\.\d+)?(?:\s?(?:-|–|to)\s?\d+(?:\.\d+)?)?\s?(?:%|per ?cent\b)"
                       r"|\b(?:1|one) in (?:every )?\d{2,}\b(?! (?:words|sentences|lines))|\b\d+ out of (?:every )?\d{2,}\b", re.I)


def foreign_figure(text: str, essay: str) -> str:
    """A percentage or "1 in 100" that isn't in the essay. MARGIN never measures shares, and the ones in books and articles rarely have a source."""
    known = _numbers(essay)
    return next((m[0] for m in FIGURE_RE.finditer(text or "") if not _numbers(m[0]) - {"one"} <= known), "")


def _names(text: str) -> set[str]:
    """Capitalised words that are not sentence-initial (likely names or places)."""
    out = set()
    t = text or ""
    for m in re.finditer(r"[A-Za-z][A-Za-z'’-]*", t):
        w = m.group().replace("’", "'").strip("'-")
        if not w or not w[0].isupper() or len(w) < 3 or not w[1:2].islower():
            continue
        prev = t[:m.start()].rstrip(" \t\"'“‘(*[")
        titled = re.search(r"\b(Mr|Mrs|Ms|Dr|St|Prof)\.$", prev)
        if not titled and (not prev or prev[-1] in ".!?:;\n—–-" or prev.endswith("…")):
            continue  # sentence-initial or after a heading/label: capitalisation says nothing
        w = re.sub(r"'s$", "", w)
        if w not in COMMON_CAPS:
            out.add(w)
    return out


def new_details(candidate: str, essay: str, extra_context: str = "") -> dict:
    """What `candidate` (a proposed rewrite) asserts that the essay does not contain.

    extra_context: other text the student wrote (prompt, metadata) whose words are not invented."""
    ref = (essay or "") + "\n" + (extra_context or "")
    ev = vocab(ref)
    cw = content_words(candidate)
    new_words = sorted({w for w in cw if _stem(w) not in ev})
    ref_lower = ref.lower()
    names = sorted(n for n in _names(candidate) if n.lower() not in ref_lower)
    nums = sorted(n for n in _numbers(candidate) - _numbers(ref))
    dialogue = []
    for m in QUOTED_RE.finditer(candidate or ""):
        q = (m.group(1) or m.group(2) or "").strip()
        if len(q.split()) >= 2 and not locate_quote(ref, q):
            dialogue.append(q)
    ratio = len(new_words) / max(1, len(set(w.lower() for w in cw)))
    return {"new_words": new_words, "names": names, "numbers": nums, "dialogue": dialogue, "new_ratio": round(ratio, 2)}


def adds_unsupported_detail(candidate: str, quote: str, essay: str, extra_context: str = "") -> tuple[bool, dict]:
    """True when a rewrite introduces facts the student never wrote: new names, numbers, dialogue, or mostly-new content.

    A rewrite may rephrase (a few new verbs or connectives are fine) but may not supply experiences."""
    if not (candidate or "").strip():
        return False, {}
    d = new_details(candidate, essay, extra_context)
    # Content words new relative to the quoted passage AND the essay: these carry the invented material.
    heavy = len(d["new_words"]) >= 3 and d["new_ratio"] > 0.35
    # Expansion: a rewrite much longer than the original is almost always adding material.
    longer = len(content_words(candidate)) > max(6, 2.2 * len(content_words(quote))) and len(d["new_words"]) >= 2
    bad = bool(d["names"] or d["numbers"] or d["dialogue"] or heavy or longer)
    return bad, d


def correction_is_minimal(quote: str, corrected: str) -> bool:
    """A grammar correction may change spelling, punctuation, agreement, or a word or two, but not add content."""
    if bool(re.search(r"\d", quote)) != bool(re.search(r"\d", corrected)):  # "forty-one" or "41" is a choice
        return False
    qv = vocab(quote)
    added = [w for w in content_words(corrected) if _stem(w) not in qv]
    removed = [w for w in content_words(quote) if _stem(w) not in vocab(corrected)]
    # Count every added word, not just content words: "a door" -> "like Mr. Oyelaran unlocking the library door" is a rewrite
    # even though each added word appears elsewhere in the essay.
    from collections import Counter
    qt, ct = Counter(re.findall(r"[a-z']+", quote.lower())), Counter(re.findall(r"[a-z']+", corrected.lower()))
    added_tokens = sum((ct - qt).values())
    if not (len(added) <= 2 and len(removed) <= 3 and added_tokens <= 3 and len(corrected) <= len(quote) * 1.5 + 12):
        return False
    # A grammar fix may respell or inflect a word, but not swap it for a different one ("worse" -> "better").
    for w in added:
        if w.lower() in GRAMMAR_WORDS:
            continue
        if not any(_stem(w) == _stem(r) or SequenceMatcher(None, w.lower(), r.lower()).ratio() >= 0.6 for r in removed):
            return False
    # ...nor drop content without replacing it.
    return sum(1 for r in removed if r.lower() not in GRAMMAR_WORDS) <= len([w for w in added if w.lower() not in GRAMMAR_WORDS]) + 1


GRAMMAR_WORDS = set("""have has had having is are was were be been being am do does did there their they're theyre it's its
whose who's who whom than then your you're a an the of to too two lot which that""".split())


# Explanations that justify a "correction" on style grounds: those belong in line comments, not corrections.
STYLE_EXPLANATION_RE = re.compile(r"\b(vague|specific|specificity|concrete|vivid|impact|impactful|engaging|compelling|flow|stronger|"
                                  r"more powerful|clarity of (?:the )?(?:idea|point)|show(?:s|ing)? rather|"
                                  r"stylistic(?:ally)?|(?:many|some|most|formal) styles?|style (?:choice|guides?)|prefer(?:red|able|ence)?|optional|smoother|"
                                  r"more (?:formal|natural|concise)|(?:would|could|might|may) (?:better|be (?:better|clearer)|read|help|improve))\b", re.I)


def is_style_explanation(explanation: str) -> bool:
    return bool(STYLE_EXPLANATION_RE.search(explanation or ""))


def without_doubled_end(quote: str, corrected: str, after: str) -> str:
    """The model often ends its version with a full stop that the essay already has right after the quoted words."""
    end = re.search(r"[.,;:!?…]+[\"”'’]?$", corrected)
    return corrected[:end.start()] if end and after.startswith(end.group()) and not quote.endswith(end.group()) else corrected


def inner_quotes(text: str) -> list[tuple[str, bool]]:
    """Quoted snippets inside commentary, each with whether it is presented as proposed wording (not a claim about the essay)."""
    out = []
    for m in QUOTED_RE.finditer(text or ""):
        q = (m.group(1) or m.group(2) or "").strip()
        if len(q.split()) < 3:
            continue
        before = (text or "")[max(0, m.start() - 30):m.start()]
        out.append((q, bool(PROPOSAL_RE.search(before))))
    # A quote the model opened but never closed (often at the end of a recommendation) is still a quote.
    t = text or ""
    last = max((m.end() for m in QUOTED_RE.finditer(t)), default=0)
    m = re.search(r"(?:^|(?<=[\s(:]))[\"“'‘]([^\"“”'‘’]{3,})$", t[last:])
    if m:
        q = m.group(1).strip().rstrip(".")
        if len(q.split()) >= 3:
            before = t[max(0, last + m.start() - 30):last + m.start()]
            out.append((q, bool(PROPOSAL_RE.search(before))))
    return out


def misquotes(text: str, essay: str) -> list[str]:
    """Snippets a comment presents as the student's words that are not in the essay."""
    from .prompts import strip_labels
    return [q for q, proposed in inner_quotes(text) if not proposed and not locate_quote(essay, strip_labels(q))]


def invented_names(text: str, essay: str, extra_context: str = "") -> list[str]:
    ref = ((essay or "") + "\n" + (extra_context or "")).lower()
    return sorted(n for n in _names(text) if n.lower() not in ref)


def paragraph_refs(text: str) -> list[int]:
    return [int(m.group(1)) for m in PARA_REF_RE.finditer(text or "")]


def fix_paragraph_ref(text: str, correct: int | None, n_paragraphs: int) -> tuple[str, str]:
    """If commentary names exactly one paragraph and it disagrees with where the quote actually is, correct it.
    Returns (text, status) where status is ok | corrected | out_of_range."""
    refs = paragraph_refs(text)
    if not refs:
        return text, "ok"
    if any(r < 1 or r > n_paragraphs for r in refs):
        return text, "out_of_range"  # the model has lost track of the essay's layout: don't trust the claim
    if correct and len(set(refs)) == 1 and refs[0] != correct:
        lead = PARA_REF_RE.search(text)
        if lead and lead.start() <= 20:  # "In P3, ..." / "P3: ..." describes where the quoted passage is
            return PARA_REF_RE.sub(f"P{correct}", text), "corrected"
        return text, "mismatch"  # may legitimately point elsewhere ("this repeats P1"); lowers confidence only
    return text, "ok"


# People and places a reviewer might presuppose ("the patient", "your coach"). Mentioning one the student never wrote
# about invents part of their life. Kept to concrete, rarely figurative nouns.
REFERENT_NOUNS = set("""patient doctor nurse surgeon teacher coach mentor tutor mother mom mum father dad brother sister sibling
grandmother grandma grandfather grandpa aunt uncle cousin friend classmate teammate boss manager customer client child kid baby
toddler neighbor neighbour stranger counselor principal professor therapist priest pastor rabbi imam dog cat puppy kitten
hospital clinic kitchen church mosque temple synagogue beach laboratory library restaurant farm garage gym classroom hotel
airport mountain lake ocean village town city suburb""".split())


AMBIGUOUS_REFERENTS = ("patient",)

# A referent also counts as mentioned when the essay uses one of these words for the same thing
# ("listen in class" licenses "classroom"; "my mother" licenses "mom").
REFERENT_ALIASES = {
    "classroom": ("class", "school", "lesson", "lecture", "seminar"),
    "classmate": ("class", "peer", "peers"),
    "teammate": ("team", "squad", "crew"),
    "teacher": ("class", "instructor"),
    "mom": ("mother", "mum", "mama"), "mum": ("mother", "mom", "mama"), "mother": ("mom", "mum", "mama"),
    "dad": ("father", "papa"), "father": ("dad", "papa"),
    "grandma": ("grandmother", "nana"), "grandmother": ("grandma", "nana"),
    "grandpa": ("grandfather",), "grandfather": ("grandpa",),
    "kid": ("child", "children", "kids"), "child": ("kid", "kids", "children"),
    "laboratory": ("lab",), "neighbor": ("neighbour",), "neighbour": ("neighbor",),
    "sibling": ("brother", "sister"), "gym": ("practice", "workout"),
    "customer": ("client", "patron", "shopper", "stranger", "counter", "cashier", "shop", "store", "laundromat", "restaurant", "cafe", "bakery"),
    "client": ("customer", "patron"), "boss": ("manager", "supervisor", "employer"), "manager": ("boss", "supervisor"),
    "doctor": ("surgeon", "physician", "pediatrician"), "hospital": ("clinic", "ward", "surgery", "icu"), "friend": ("friendship",),
    "kitchen": ("stove", "oven", "cook", "sink", "fridge"), "baby": ("infant", "newborn"), "counselor": ("counsellor",), "library": ("librarian",),
    "city": ("cities", "downtown", "urban"), "town": ("hometown", "township"), "suburb": ("suburbs", "suburban"),
}


SINGULAR = {n: n for n in REFERENT_NOUNS} | {
    "children" if n == "child" else n[:-1] + "ies" if n[-1] == "y" and n[-2] not in "aeiou" else n + "es" if n.endswith(("ch", "s")) else n + "s": n for n in REFERENT_NOUNS}


@lru_cache(maxsize=16)
def _mentioned(ref: str) -> frozenset[str]:
    """Which of these people and places a draft has, in one word or another."""
    said = set(vocab(ref))
    # Words that are also adjectives ("I am more patient now") count as a person only after a determiner or as a plural.
    for w in AMBIGUOUS_REFERENTS:
        if not re.search(rf"\b(the|a|an|my|our|his|her|their|this|that|each|every|one|another)\s+{w}\b|\b{w}s\b", ref, re.I):
            said.discard(_stem(w))
    return frozenset(n for n in REFERENT_NOUNS if any(_stem(w) in said for w in (n, *REFERENT_ALIASES.get(n, ()))))


# Every college has these: a note on an essay about one may say that none is named ("no professor or lab"). "The professor" would still be invented.
AT_A_COLLEGE = {"professor", "laboratory", "library", "classroom", "mentor"}
COLLEGE_RE = re.compile(r"\b(college|university)\b", re.I)
DEFINITE = {"the", "your", "his", "her", "their", "this", "that", "these", "those"}


def invented_referents(commentary: str, essay: str, extra_context: str = "") -> list[str]:
    """People or places named in commentary that the essay (and the student's own metadata) never mention."""
    words = re.findall(r"[a-z]+", (commentary or "").lower())
    anyones = AT_A_COLLEGE if COLLEGE_RE.search(extra_context or "") else ()
    named = dict.fromkeys(SINGULAR[w] for i, w in enumerate(words) if w in SINGULAR and (SINGULAR[w] not in anyones or DEFINITE & set(words[max(0, i - 2):i])))
    return [n for n in named if n not in _mentioned((essay or "") + "\n" + (extra_context or ""))]


def strip_invented_examples(commentary: str, essay: str, extra_context: str = "") -> tuple[str, int]:
    """Remove proposed example wording ("e.g. 'One evening I saw...'") that supplies events the essay doesn't contain.

    The advice around it stays; only the made-up example goes."""
    out, removed = commentary or "", 0
    for q, proposed in inner_quotes(out):
        if not proposed:
            continue
        d = new_details(q, essay, extra_context)
        if not (d["names"] or d["numbers"] or (len(d["new_words"]) >= 3 and d["new_ratio"] > 0.35)):
            continue
        i = out.find(q)
        if i < 0:
            continue
        j = i + len(q) + 1  # past the closing quote mark
        open_paren = out.rfind("(", 0, i)
        close_paren = out.find(")", j - 1)
        if open_paren != -1 and close_paren != -1 and i - open_paren <= 40 and "(" not in out[open_paren + 1:i] and ")" not in out[open_paren:i]:
            a, b = open_paren, close_paren + 1
        else:
            lead = re.search(r"[,;:]?\s*(\(?e\.g\.,?|for example,?|such as|like|something like|for instance,?)\s*[\"“'‘]?$", out[max(0, i - 40):i], re.I)
            a = max(0, i - 40) + lead.start() if lead else i - 1
            b = j
        out = (out[:a].rstrip() + " " + out[b:].lstrip()).strip()
        out = re.sub(r"\s+([,.;:!?])", r"\1", re.sub(r"\s{2,}", " ", out))
        removed += 1
    return out, removed
