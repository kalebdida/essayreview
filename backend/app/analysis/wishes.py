"""What students chose when they set MARGIN up: how it talks to them, how much it marks, whose spelling is right and how they apply.

Every choice changes what the model is asked. The usual ones (balanced, moderate, American, a domestic applicant) add nothing: then a review is
asked for in exactly the words that the evaluation measures."""
import re

from .schema import KINDS

TONE = {
    "gentle": "HOW TO SAY IT: this student asked for gentle feedback. Word every problem kindly, as something to try next and never as the writer's fault. "
              "Kind words don't make a problem smaller: name it clearly, keep its priority and leave none out.",
    "direct": 'HOW TO SAY IT: this student asked for blunt feedback. Say straight out what fails and what to cut or change. No softening words ("might", "perhaps", '
              '"could", "a little") and no consolation. Be blunt about the text, never about the person.',
}
HOW_MUCH = {
    "light": "HOW MUCH TO MARK: this student asked for light editing. Mark only what matters most, and leave out polish and matters of taste.",
    "thorough": "HOW MUCH TO MARK: this student asked for thorough editing. After the biggest problems also mark the smaller ones that a careful editor would not let pass. "
                "Every note still has to be worth making.",
}
SPELLING = {
    "british": 'SPELLING: this student writes British English ("colour", "organise", "travelled", single quotation marks). That is correct here.',
    "other": "SPELLING: British and American spelling are both correct here, as long as the draft keeps to one of them.",
}
APPLIES = {
    "international": "THE WRITER applies from another country. Where a reader abroad would not know a local word, school or custom, ask for the few words that explain it.",
    "transfer": "THE WRITER already studies at one college and wants to change to another. What they did, learned and miss there matters more than their years at school.",
    "scholarship": "THE WRITER applies for a scholarship. What they did, what came of it and what they plan have to be clear.",
}
CHOICES = {"tone": TONE, "editing_intensity": HOW_MUCH, "english_variant": SPELLING, "applicant_type": APPLIES}


def wishes(preferences: dict | None) -> dict[str, str]:
    """The choices that change something. They are stored as the browser sent them, so nothing but these known words may reach the model."""
    return {k: v for k, said in CHOICES.items() if (v := (preferences or {}).get(k)) in said}


def told(wants: dict[str, str] | None, job: str = "") -> list[str]:
    """What the model is told about them. `job`: the part of a report it writes (schema.PARTS), "" for a whole one."""
    of = {"tone": True, "editing_intensity": job not in ("keep", "judge"), "english_variant": job in ("", "keep"), "applicant_type": job in ("", "changes", "ask", "judge")}
    return [CHOICES[k][v] for k, v in (wants or {}).items() if of[k]]


def as_much_as_wanted(name: str, mode: dict, wants: dict[str, str] | None) -> dict:
    """The review mode with fewer or more notes. Errors are listed as always: they are wrong whatever somebody asked for."""
    much = (wants or {}).get("editing_intensity")
    if not much:
        return mode
    few = much == "light"
    def of(n: int) -> int:
        return (n + 1) // 2 if few else round(n * 1.6)
    low, high = mode["line_comments"]
    return mode | {"line_comments": (0 if few else low, of(high)), "changes": 2 if few else 4} | ({"kinds": {k: of(n) for k, n in KINDS[name].items()}} if name in KINDS else {})


# Spellings that differ between British and American English: endings first, then single words.
_ENDINGS = [(re.compile(a), b) for a, b in (
    (r"(?<=[a-z]{2})our(?=(s|ed|ing|ful|fully|less|ite|ites|hood|hoods|able|er|ers|al|y)?$)", "or"), (r"(?<=[a-z]{2})is(?=(e|ed|es|ing|er|ers|ation|ations)$)", "iz"),
    (r"(?<=ly)s(?=(e|ed|es|ing|er|ers)$)", "z"), (r"(?<=[a-z][bt])re(?=(s|d)?$)", "er"), (r"ll(?=(ed|ing|er|ers|or|ors|ous)$)", "l"), (r"(?<=[a-z]{2})ogue(?=s?$)", "og"),
    (r"(?<=en)ce(?=s?$)", "se"), (r"wards$", "ward"), (r"(?<=(arn|eam|url|urn|ell|oil))t$", "ed"))]
_WORDS = dict(p.split("/") for p in (
    "grey/gray greys/grays programme/program programmes/programs practise/practice practised/practiced practising/practicing cheque/check cheques/checks cosy/cozy "
    "sceptical/skeptical sceptic/skeptic mum/mom mums/moms maths/math ageing/aging judgement/judgment judgements/judgments pyjamas/pajamas moustache/mustache "
    "plough/plow ploughed/plowed tyre/tire tyres/tires kerb/curb storey/story storeys/stories aluminium/aluminum jewellery/jewelry whilst/while amongst/among "
    "fulfil/fulfill fulfils/fulfills fulfilment/fulfillment enrol/enroll enrolment/enrollment skilful/skillful skilfully/skillfully wilful/willful manoeuvre/maneuver "
    "encyclopaedia/encyclopedia paediatric/pediatric anaesthetic/anesthetic spelt/spelled learnt/learned leapt/leaped dreamt/dreamed burnt/burned").split())


def _one_way(word: str) -> str:
    word = word.lower().replace("\u2019", "'")
    if word.endswith("'s"):
        return _one_way(word[:-2]) + "'s"
    if word in _WORDS:
        return _WORDS[word]
    for ending, other in _ENDINGS:
        word = ending.sub(other, word)
    return word


def only_the_other_spelling(quote: str, corrected: str) -> bool:
    """Whether a correction only turns British spelling into American or the other way round."""
    a, b = (re.findall(r"[^\W\d_]+(?:['\u2019-][^\W\d_]+)*", s) for s in (quote, corrected))
    return a != b and len(a) == len(b) and all(x == y or x.lower() != y.lower() and _one_way(x) == _one_way(y) for x, y in zip(a, b))
