"""Quick signs in a draft that a particular lesson may help. They only choose which lessons the reviewer reads before it judges;
nothing here is shown to the student or treated as a finding."""
import re

from .text_stats import paragraphs, sentences

ME = re.compile(r"\b(?:i|me|my|mine|myself)\b", re.I)
OTHERS = re.compile(r"\b(?:he|she|him|his|her|hers|himself|herself)\b", re.I)
THINKING = re.compile(r"\bi (?:\w+ )?(?:think|thought|realiz|realis|learn|wonder|believ|understood|understand|used to|knew|know|felt|feel|noticed|notice|saw|see|wanted|want|wish|"
                      r"decided|remember|doubt)|\b(?:maybe|perhaps)\b|\bwhy i\b|\bwhat i\b", re.I)
AWARDS = re.compile(r"\b(?:president|captain|founder|founded|award|awards|medal|trophy|first place|varsity|honou?rs?|gpa|valedictorian|elected|leadership position|nationals?|"
                    r"finalist|scholarship|certificate|ranked)\b", re.I)
SIGNS = [
    ("first", re.compile(r"\b(?:dictionary|webster|defines?)\b|^[\"\u201c]|ever since|as long as i can remember|from a young age|since i was|as a (?:child|kid)|throughout history|in today's", re.I),
     "opening first sentence borrowed quotation definition set-up late start"),
    ("last", re.compile(r"\bin conclusion\b|\bto conclude\b|\ball in all\b|\btaught me\b|\bi (?:have )?learned\b|\bmade me who i am\b|\bthis experience\b|\bi realized\b|\bi realised\b", re.I),
     "ending announces lesson final paragraph conclusion"),
    ("all", re.compile(r"\bi(?:'m| am| have always been| consider myself)(?: \w+)? (?:passionate|dedicated|determined|hard-?working|curious|creative|resilient|compassionate|a leader|a (?:natural|born|strong|good|great) \w+|"
                       r"a (?:hard worker|people person|problem solver|perfectionist|team player))\b", re.I),
     "claim about yourself quality trait without proof evidence"),
    ("all", re.compile(r"\bunlike (?:most|other|many|my)\b|\bwhile (?:other|most) (?:people|students|kids|teens|teenagers|girls|boys)\b|\bother (?:students|kids|teenagers) (?:my age|would|just|only)\b|"
                       r"\bmost (?:students|kids|people|teenagers) my age\b", re.I),
     "comparison with other students classmates condescending"),
]
BROCHURE = "college praise brochure ranking reputation could describe any college"
SOMEONE_ELSE = "another person relative coach becomes the main character"
RESUME = "list of achievements titles awards resume"
NO_THINKING = "events narrated without thinking reflection meaning"
PHRASES = [BROCHURE, SOMEONE_ELSE, RESUME, NO_THINKING, *(topic for *_, topic in SIGNS)]
PRAISE = re.compile(r"prestig|world[- ]class|renowned|top[- ]ranked|\brank|beautiful campus|diverse (?:student|community|body)|small class|great professors|excellent (?:faculty|professors|education)|"
                    r"amazing (?:school|campus|opportunit)|best (?:school|college|university|universities)", re.I)


def signals(text: str, category: str = "") -> list[str]:
    """Search phrases for the lessons this draft seems to need, at most three, strongest first."""
    sents, paras = [s["text"] for s in sentences(text)], [p["text"] for p in paragraphs(text)]
    if len(sents) < 3:
        return []
    out = []
    if category == "why_college" and PRAISE.search(text):
        out.append(BROCHURE)
    if len(OTHERS.findall(text)) > 1.2 * len(ME.findall(text)) and len(OTHERS.findall(text)) >= 8:
        out.append(SOMEONE_ELSE)
    if len(AWARDS.findall(text)) >= 4:
        out.append(RESUME)
    where = {"first": sents[0], "last": paras[-1], "all": text}
    out += [topic for part, sign, topic in SIGNS if sign.search(where[part])]
    if category in ("", "personal_statement", "community", "activity", "diversity") and sum(bool(THINKING.search(s)) for s in sents) < 0.08 * len(sents):
        out.append(NO_THINKING)
    return out[:3]


COLLEGE = re.compile(r"\b(?:University of(?: [A-Z][\w'\u2019-]+)+|(?:St\. )?(?:[A-Z][\w&'\u2019-]+ ){1,3}(?:University|College|Institute of Technology))\b")
COMMON = {"university", "college", "institute", "technology", "of", "the", "community", "state", "at", "my", "in"}


def other_colleges(text: str, institution: str) -> list[str]:
    """Colleges the draft names that are not the one it is written for: an essay reused without changing the name."""
    own = set(re.findall(r"\w+", institution.lower())) - COMMON
    out = []
    for m in COLLEGE.finditer(text) if own else ():
        words = set(re.findall(r"\w+", m.group().lower())) - COMMON
        if words and not words & own and m.group() not in out:
            out.append(re.sub(r"^(?:The|At|My|In) ", "", m.group()))
    return out[:3]


def glance(text: str) -> dict:
    """What can be seen at once, without the model: how the essay reads to someone who only skims, and where the writer's own thinking sits.
    Thinking is found by its wording ("I wondered", "I used to"), so it is a rough guide and is presented as one."""
    paras, everyone = [], {"you": 0, "others": 0}
    for p in paragraphs(text):
        sents = [s["text"] for s in sentences(p["text"])]
        if not sents:
            continue
        paras.append({"first": sents[0].strip(), "sentences": len(sents), "thinking": sum(bool(THINKING.search(s)) for s in sents), "words": p["words"]})
        everyone["you"] += sum(bool(ME.search(s)) for s in sents)
        everyone["others"] += sum(bool(OTHERS.search(s)) and not ME.search(s) for s in sents)
    return {"paragraphs": paras, "sentences": sum(p["sentences"] for p in paras), "thinking": sum(p["thinking"] for p in paras), **everyone}
