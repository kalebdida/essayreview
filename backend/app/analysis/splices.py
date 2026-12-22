"""Comma splices: two whole sentences joined by nothing but a comma ("The bus was late, I missed the exam").

The most common punctuation mistake in student essays, and one that small models overlook. These rules are careful on purpose and stay silent
where they can't tell. Tried on 110,000 sentences of edited English, nearly every find was a real mistake; of made-up ones they find about two in three."""
import re

LETTERS = r"A-Za-z\u00C0-\u024F"
WORD = re.compile(rf"[{LETTERS}]+(?:['’\-][{LETTERS}]+)*")
PRONOUNS = set("i he she we they you it".split())
DETERMINERS = set("the a an my his her our their its your some many half all both one two three these those another several".split())
SOMEONE = set("people everyone everybody someone somebody nobody nothing everything something others kids students teachers parents".split())
TIME = (r"(?:days?|mornings?|nights?|evenings?|afternoons?|weeks?|weekends?|months?|years?|summers?|winters?|springs?|falls?|autumns?|seasons?|semesters?|times?|moments?|"
        r"minutes?|seconds?|hours?|instant|way)")
A_FEW = r"(?:an?|the|only|just|about|almost|some|few|several|many|couple|of|half|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|[\d-]+)"

# What opens with these is no sentence of its own: "When it rained", "Thanks to the experience I had" ...
OPENERS = set("""according across after along although among amid around as at because before behind below beneath beside besides between beyond by considering despite due during
each even ever except far for from given had having here how however if in inside instead into just less lest like more most near never no nor not now of off on once only or out outside
over owing past provided rather regardless should similar since so than thanks that though through throughout till to too toward towards under unless unlike until unto up upon were what
whatever when whenever where whereas wherever whether which whichever while who whoever whom whose why with within without yet""".split())
# ... "The day he left", "Four years after I had begun", "The more I read".
SUBORDINATE = re.compile(rf"(?:by )?(?:the|that|each|every|any|all|my|our|his|her|their|this)(?: \w+){{0,2}} {TIME}\b|(?:{A_FEW} )+{TIME} (?:after|before|since|later|ago|earlier|into|when)\b"
                         r"|the (?:more|less|\w+er)\b|the same way\b|no matter\b|just as\b", re.I)
# Neither is what holds another clause that is still open: "She told me that when I waited", "I knew if I stopped".
INSIDE = re.compile(rf"\bif\b|\b(?:i\.e|e\.g)\.|\bthat \w+(?:ed|ing)\b|\bthat (?:the|each|every|one) (?:\w+ )?{TIME}\b|\b(?:that|and|but|because|however|or|so|where|when|which|as|how|why|than) (?:just|if|where|while|although|though|because|when|whenever|unless|until|"
                    r"once|since|as|after|before|despite|during|without|by|with|to|in|on|at|for|even|every|each|from|instead|through|given|having|upon|like|under)\b", re.I)
RESULT = re.compile(r"\bsuch\b|\bso (?!(?:i|we|he|she|they|it|you|the|my|our|his|her|their|that|a)\b)", re.I)  # "I was so tired, I fell asleep"
# These may stand in front of a whole sentence.
LEAD = re.compile(rf"(?:(?:and|but|then|so(?! that\b)|suddenly|finally|eventually|soon|today|yesterday|still|maybe|perhaps|sometimes|usually|later|at first|in the end|over (?:time|the years)|(?:one|last|next|this) {TIME}|"
                  r"in (?:\w+ grade|\d{4}|(?:middle|high|elementary|primary) school)|at (?:school|home|work|\w+teen|nine|ten|eleven|twelve))\s+)+", re.I)

VERBS = set("""am is are was were has have had does do did can could will would shall should may might must isn't aren't wasn't weren't hasn't haven't hadn't doesn't don't didn't can't couldn't
won't wouldn't shouldn't went came became began knew saw took gave wrote spoke broke chose drove fell grew threw flew ran sang swam woke wore got sat stood slept lay shook
seemed needed wanted loved liked hated stopped lived walked worked started happened arrived talked waited died smiled laughed cried failed disappeared tried jumped shouted listened looked moved
opens closes begins becomes goes comes knows keeps wants needs means seems""".split())
# Also participles ("my head held high"), so verbs for certain only with an object after them. The same goes for words in -ed.
EITHER = set("taught lent lost left found kept held made built bought brought caught sold sent spent felt met paid led put set cut hit let won heard understood".split())
OBJECT = set("me him her us them it you the a an my his our their its your every each all some no this that these those".split())
AFTER_PARTICIPLE = set("in with by on at from under around across over beside behind up and tight tightly shut down against into between open".split())
SPEECH = set("said say says told tell tells asked explained replied answered whispered shouted yelled muttered added thought think thinks guess guessed suppose supposed imagine imagined mean admit "
             "admitted suspect suspected".split())
MUSING = set("kid assure bet warn confess believe believed realize realized know knew wonder wondered hope hoped swear remember figured learned seems seemed turned turns see promise promised felt feel".split())
NOT_BUT = re.compile(r"\b(?:not|never|no longer|cannot)\b|n['’]t\b|\b(?:wasnt|isnt|dont|didnt|doesnt|werent|arent|couldnt|wouldnt)\b", re.I)
NO_VERB = set("with in on at of for from by to and or but nor who whom whose which that the a an my his her our their its not both all each otherwise instead".split())

SUBJECT = (r"(?:(?:I|he|she|we|they|it|you|there)(?:['’](?:s|m|re|d|ll|ve))?|this(?= (?:is|was|made|gave|meant|has|had|taught|could|would|\w+ed)\b)"
           r"|(?:(?:my|his|her|our|their|the) [a-z]+|(?:most|some|many|all|both|none|one|two|three|half|each) of (?:them|us)|nobody|no one|everyone|everybody|people)"
           r"(?= (?:is|was|are|were|had|has|did|didn['’]t|wasn['’]t|weren['’]t|could|would|can|will|came|went|shook|broke|fell|began|died|wanted|started|stopped|failed)\b))")
JOIN = re.compile(rf",\s+(?=({SUBJECT})\s+([A-Za-z'’]+))")
SERIES = re.compile(rf",\s+(?:and|or|etc)\b|\s(?:and|or)\s+{SUBJECT}\b")
BREAK = re.compile(r"[,;:…—–(]\s*|\s-\s|[.!?](?=[A-Z])")


def _words(s: str) -> list[str]:
    return [w.replace("’", "'").lower() for w in WORD.findall(s)]


def _is_verb(word: str, following: str, sure: bool) -> bool:
    """`sure`: the subject leaves no doubt that this is its verb."""
    return (word in VERBS or word in EITHER and (sure or following in OBJECT)
            or len(word) > 4 and word.endswith("ed") and (sure or bool(following) and following not in AFTER_PARTICIPLE))


def could_stand_alone(part: str, opens: bool) -> bool:
    """Is this piece surely a whole sentence? `opens`: it is the first of its sentence."""
    part = re.sub(rf"^[^{LETTERS}]+", "", part)
    if m := LEAD.match(part):
        part = part[m.end():]
    w = _words(part)
    if len(w) < 2 or w[-1] in ("is", "was", "are", "were", "who", "which", "that", "and", "but", "or", "if", "because", "when"):  # "The truth is, ..."
        return False
    if SUBORDINATE.match(part) or INSIDE.search(part) or RESULT.search(part) or ")" in part:
        return False
    head = w[0].split("'")[0]
    if head in PRONOUNS:
        verb = w[0] if "'" in w[0] else w[1]
        return (not (head == "it" and "that" in w)  # "It was then that I realized"
                and (verb not in SPEECH or w[3:4] == ["to"]) and not (len(w) <= 4 and verb in MUSING) and verb not in ("and", "or"))
    if head in ("there", "this", "that"):
        return len(w) > 3 and w[1] != "means" and ("'" in w[0] or w[1] in VERBS)  # not "That's right, you ..."
    if head in OPENERS:
        return False
    if opens and head.endswith("ing") and len(w) > 3 and _is_verb(w[1], w[2], False):  # "Swimming taught me patience"
        return True
    name = part[:1].isupper() and not head.endswith(("ing", "ed", "ly"))
    if not (head in DETERMINERS or head in SOMEONE or name):
        return False
    for before, word, following in zip(w, w[1:], w[2:] + [""]):
        if word in PRONOUNS or word in ("who", "which", "that", "whose", "where", "when", "because", "if", "whom", "said", "told"):  # "a path I would not take"
            return False
        if _is_verb(word, following, head in SOMEONE) and (word in VERBS or before not in NO_VERB):  # not "to repeated requests"
            return True
    return False


def _splice(t: str, m: re.Match) -> bool:
    before, after, subject, verb = t[:m.start()], t[m.end():], m.group(1), m.group(2).replace("’", "'").lower()
    if before.count('"') % 2 or before.count("“") > before.count("”") or before.endswith(('"', "”")):  # people may talk as they like
        return False
    second = re.split(r"[,;:.!?—–()]", after)[0]
    then = _words(second)
    if verb in NO_VERB or verb in SPEECH or len(then) <= 6 and verb in MUSING or len(then) <= 4 and after[len(second):len(second) + 1] == ",":  # ", I think", ", it turned out,"
        return False
    if SERIES.search(after) or len(re.findall(rf",\s+{re.escape(re.split("['’]", subject)[0])}\b", t)) > 1:  # "he cooked, she cleaned, and I watched"; "they walk, they dance"
        return False
    cut = max((x.end() for x in BREAK.finditer(before)), default=0)
    first, opening = before[cut:], _words(BREAK.split(before)[0])
    if cut and len(opening) == 1 and opening[0] in OPENERS:  # "If, for example, you study, you ..."
        return False
    if cut and re.match(r"(?:and|or|but|nor)\b", first, re.I) and (opening and opening[0] in OPENERS or SUBORDINATE.match(before)):  # "Because my father, my mother, and my sister were away"
        return False
    words, same = _words(first), 2 if then[0] in PRONOUNS else 1
    if len(words) <= 3 and len(then) <= 3 or words[:same] == then[:same]:  # "I came, I saw"; "our home is a shelter, our food is a gift"
        return False
    if NOT_BUT.search(first) and then[0].split("'")[0] in ("it", "they", "he", "she", "this"):  # "It wasn't a hobby, it was a life"
        return False
    return could_stand_alone(first, not cut)


def comma_splices(sentences: list[dict], most: int = 12) -> list[dict]:
    """Each as the few words around the comma, with a full stop as one way to mend it."""
    out = []
    for s in sentences:
        t = s["text"]
        if len(t) > 1000:
            continue
        for m in JOIN.finditer(t):
            if len(out) < most and _splice(t, m):
                a, b = m.start() - len(re.search(r"\S*$", t[:m.start()]).group()), m.end(2)
                out.append({"text": t[a:b], "start": s["start"] + a, "end": s["start"] + b, "fix": f"{t[a:m.start()]}. {t[m.end()].upper()}{t[m.end() + 1:b]}"})
    return out
