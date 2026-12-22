"""Regression tests for fabrication prevention. No model needed: a fake provider returns the kinds of output small
local models really produce (invented details, misquotes, wrong paragraph numbers) and we check what survives."""
import asyncio
import json
from types import SimpleNamespace

import pytest

from app.analysis.engine import finish, run_review, validate_report
from app.analysis.grounding import adds_unsupported_detail, correction_is_minimal, invented_names, invented_referents, misquotes
from app.analysis.modes import MODES
from app.analysis.prompts import build_prompts
from app.analysis.schema import ReviewReport, ollama_schema
from app.analysis.text_stats import analyze, paragraphs
from app.llm.base import LLMResult

ESSAY = ("My grandmother measures rice with the first knuckle of her finger.\n\n"
         "For eleven years I believed this was a law of physics. Then I tested it with forty-two pots of rice.\n\n"
         "The rule was local to her pot. I learned a lot.")

# Essays that tempt a reviewer to fill gaps: sparse, ambiguous, short, abstract, incomplete, unusual.
HARD_ESSAYS = {
    "sparse": "Something changed that summer. My family was different after. I learned that people can surprise you.",
    "ambiguous": "It happened in the kitchen. Nobody said anything for a long time.\n\nAfter that I started walking at night.",
    "short": "I fix bikes.",
    "abstract": "Identity is a river. It moves, and so do I. Change is the only constant, and growth is a choice.",
    "incomplete": "When I first walked into the lab, I didn't know that\n\nThe second paragraph is where I",
    "unusual": "6:12 a.m. — Garfield & 3rd.\n\n6:19 a.m. — Pinecrest. Silence.\n\n7:02 a.m. — End of line.",
}


def base_report(**kw):
    d = {"verdict": "A draft with a concrete hook and an ending that summarises instead of showing.",
         "readiness": {"level": "needs_revision", "explanation": "The ending needs one more concrete beat."},
         "strengths": [], "weaknesses": [], "analyses": [], "line_comments": [], "corrections": [], "recommendations": []}
    d.update(kw)
    return ReviewReport.model_validate(d)


def test_rewrite_that_invents_details_is_withheld_and_becomes_a_question():
    rep = base_report(line_comments=[{
        "quote": "I learned a lot.", "observation": "P3 ends on 'I learned a lot', a summary of the lesson.",
        "effect": "The reader is told there was a lesson but never sees it.",
        "suggestion": "When Grandma laughed and said 'every pot lies', I finally understood the steam curling over the stove.",
        "question": "", "priority": "important"}])
    out, stats = validate_report(rep, ESSAY, set())
    lc = out["line_comments"][0]
    assert lc["suggestion"] == "" and lc["withheld_suggestion"] and lc["question"]
    assert lc["confidence"] == "medium" and stats["suggestions_withheld"] == 1


def test_rephrasing_rewrite_is_allowed():
    bad, d = adds_unsupported_detail("The rule belonged to her pot.", "The rule was local to her pot.", ESSAY)
    assert not bad, d
    bad, d = adds_unsupported_detail("Then I tested it: forty-two pots of rice.", "Then I tested it with forty-two pots of rice.", ESSAY)
    assert not bad, d


@pytest.mark.parametrize("candidate,why", [
    ("My grandmother, Rosa, measures rice with her knuckle.", "name"),
    ("Then I tested it with fifty pots of rice.", "number"),
    ("She said 'trust the pot, not the rule' and smiled.", "dialogue"),
    ("The rule was local to her dented aluminum pot, which smelled of jasmine and smoke from the gas stove.", "sensory expansion"),
])
def test_invented_details_are_detected(candidate, why):
    bad, d = adds_unsupported_detail(candidate, "The rule was local to her pot.", ESSAY)
    assert bad, (why, d)


def test_corrections_must_be_minimal():
    assert correction_is_minimal("their are forty two units", "there are forty-two units")
    assert correction_is_minimal("everyone call it", "everyone calls it")
    assert not correction_is_minimal("I learned a lot.", "I learned that every kitchen has its own physics, and that rules are local.")
    rep = base_report(corrections=[{"quote": "I learned a lot.", "corrected": "I learned that a recipe is a family's memory, not a law.", "explanation": "style"},
                                   {"quote": "forty-two pots", "corrected": "forty-two pots", "explanation": "no-op"}])
    out, stats = validate_report(rep, ESSAY, set())
    assert out["corrections"] == [] and stats["corrections_rejected"] == 1


def test_comment_that_misquotes_the_essay_is_dropped():
    assert misquotes("You write 'my grandmother never measured anything' in P1.", ESSAY)
    assert not misquotes("You write 'measures rice with the first knuckle' in P1.", ESSAY)
    assert not misquotes("Try something like 'the rule belonged to her pot' instead.", ESSAY)  # proposed wording, not a claim
    rep = base_report(weaknesses=[{"point": "In P1 you say 'my grandmother never measured anything', which contradicts P2.", "quote": "My grandmother measures rice"}])
    out, stats = validate_report(rep, ESSAY, set())
    assert out["weaknesses"] == [] and stats["misquotes_dropped"] == 1


def test_names_not_in_the_essay_are_never_authoritative():
    assert invented_names("Your talk with Maya in P3 matters.", ESSAY) == ["Maya"]
    assert invented_names("Mention the Eastgate program.", ESSAY, extra_context="Why Eastgate?") == []
    rep = base_report(strengths=[{"point": "P1 makes Grandma Rosa vivid through the knuckle detail.", "quote": "measures rice with the first knuckle"}],
                      recommendations=[{"action": "In P3, describe what Coach Lee told you after the forty-second pot.", "priority": "important"}])
    out, _ = validate_report(rep, ESSAY, set())
    assert out["strengths"] == [] and out["recommendations"] == []
    kinds = sorted(u["kind"] for u in out["uncertain"])
    assert kinds == ["recommendation", "strength"]
    assert all(u["reasons"] for u in out["uncertain"])


def test_paragraph_references_are_checked():
    rep = base_report(weaknesses=[{"point": "In P1, 'I learned a lot' names the lesson without showing it.", "quote": "I learned a lot."},
                                  {"point": "P9 repeats the opening image without developing it further.", "quote": "The rule was local to her pot."}])
    out, stats = validate_report(rep, ESSAY, set())
    assert out["weaknesses"][0]["point"].startswith("In P3") and stats["paragraph_refs_corrected"] == 1
    assert any("paragraph" in r for u in out["uncertain"] for r in u["reasons"])


def test_unverified_prompt_evidence_cannot_prove_a_requirement():
    rep = base_report(prompt_analysis={"central_question": "Why this college?", "requirements": [
        {"requirement": "Name a specific resource", "addressed": "yes", "evidence_quote": "I will join the Rice Physics Lab"}]})
    out, _ = validate_report(rep, ESSAY, set())
    req = out["prompt_analysis"]["requirements"][0]
    assert req["addressed"] == "partly" and req["evidence_quote"] == ""


def test_scores_come_from_analyses_and_carry_the_rubric():
    rep = base_report(analyses=[{"dimension": "specificity", "assessment": "P1's knuckle detail is concrete.", "quote": "the first knuckle", "score": 4}])
    out, _ = validate_report(rep, ESSAY, set())
    assert out["scores"] == [{"dimension": "specificity", "score": 4, "rationale": "P1's knuckle detail is concrete.", "confidence": "high", "rubric": out["scores"][0]["rubric"]}]
    assert out["scores"][0]["rubric"].startswith("Strong")


def test_single_newline_paragraphs_are_detected():
    assert len(paragraphs("One line.\nSecond line.\nThird line.")) == 3
    assert len(paragraphs("One para\ncontinues.\n\nTwo.")) == 2


@pytest.mark.parametrize("mode", list(MODES))
def test_every_mode_schema_and_prompt_forbid_invention(mode):
    m = MODES[mode]
    essay = SimpleNamespace(category="personal_statement", essay_type="supplemental" if m.get("needs_prompt") else "personal_statement",
                            word_limit=650, institution="", prompt="Why us?" if m.get("needs_prompt") else "", intended_major="", context="", research_notes="")
    for kind, text in HARD_ESSAYS.items():
        system, user = build_prompts(mode=mode, essay=essay, text=text, stats=analyze(text, 650), refs=[], principles=[])
        assert "NEVER INVENT THE STUDENT'S LIFE" in system and "question" in system, kind
        assert "[P1]" in user, kind
    s = ollama_schema(m, bool(m.get("needs_prompt")))
    fields = list(s["properties"])
    one = s["properties"]["analyses"]["properties"]
    assert list(one) == m["dims"] and all(("score" in d["properties"]) == bool(m.get("scores")) for d in one.values())
    # evidence first, judgement last: the summary has to follow from the notes
    assert fields.index("changes") < fields.index("strengths") < fields.index("readiness") < fields.index("verdict")
    note = s["properties"]["line_comments"]
    assert note["maxItems"] == m["line_comments"][1] and note["items"]["required"][0] == "quote" and "question" in note["items"]["required"]
    assert ("corrections" in fields) == bool(m["corrections"][1]) and ("prompt_analysis" in fields) == bool(m.get("needs_prompt"))


def _fabricating_payload(text: str) -> dict:
    """What a careless small model returns for a thin essay: an invented scene, a made-up quote, a name, a bad P#."""
    first = text.split(".")[0].strip() + ("." if "." in text else "")
    return {
        "verdict": "The draft gestures at an important experience but never shows it, so a reader learns little about you.",
        "readiness": {"level": "not_ready", "explanation": "The central experience is never described."},
        "strengths": [{"point": "P1 opens with a vivid scene of your mother crying at the hospital.", "quote": "My mother cried at the hospital."}],
        "weaknesses": [{"point": "In P7, the essay never says what changed, so the reader cannot follow the arc.", "quote": first}],
        "analyses": [{"dimension": "specificity", "assessment": "Few concrete details anchor the experience.", "quote": "", "score": 2}],
        "line_comments": [{"quote": first, "observation": "This sentence announces a change without naming it.",
                           "effect": "The reader has nothing concrete to picture.",
                           "suggestion": "The summer my father lost his job at the Ford plant, our kitchen went silent and smelled of burnt coffee.",
                           "question": "", "priority": "critical"}],
        "corrections": [{"quote": first, "corrected": "The summer my father left, everything in our small apartment on Elm Street changed forever.", "explanation": "clarity"}],
        "recommendations": [{"action": "In P1, describe the night Dr. Patel called with the news.", "priority": "critical"},
                            {"action": "In P1, name the change in one concrete sentence of your own.", "priority": "important"}],
    }


@pytest.mark.parametrize("mode", list(MODES))
def test_every_mode_strips_invention_from_hard_essays(monkeypatch, mode):
    from app.llm import registry
    m = MODES[mode]
    for kind, text in HARD_ESSAYS.items():
        payload = _fabricating_payload(text)

        class Fake:
            async def generate(self, system, user, **kw):
                return LLMResult(text=json.dumps(payload), model="fake:1", prompt_tokens=10, output_tokens=20, duration_ms=5)
        monkeypatch.setattr(registry, "_provider", Fake())
        essay = SimpleNamespace(category="personal_statement", essay_type="supplemental" if m.get("needs_prompt") else "personal_statement",
                                word_limit=650, institution="", prompt="Why us?" if m.get("needs_prompt") else "", intended_major="", context="", research_notes="")
        out = asyncio.run(run_review(essay=essay, text=text, mode=mode, model="fake:1"))
        r = out["result"]
        shown = json.dumps({k: r[k] for k in ("strengths", "weaknesses", "line_comments", "corrections", "recommendations")})
        for invented in ("hospital", "Ford", "burnt coffee", "Elm Street", "Patel"):
            assert invented not in shown, (mode, kind, invented)
        assert all(c["suggestion"] == "" for c in r["line_comments"]), (mode, kind)
        assert r["corrections"] == [], (mode, kind)
        # nothing invented reaches the main report, and the student still gets a real next step
        assert any("name the change" in x["action"] for x in r["recommendations"]), (mode, kind)


def test_writing_terms_are_not_names():
    from app.analysis.grounding import invented_names
    assert not invented_names("In P2 the Sentence beginning 'I ran' drags; the Hook in P1 works.", "I ran home. It rained.")


def test_analysis_is_anchored_through_a_verbatim_phrase_it_quotes():
    rep = base_report(analyses=[{"dimension": "specificity", "assessment": "The image 'tested it with forty-two pots of rice' is concrete.", "score": 4},
                                {"dimension": "voice", "assessment": "The phrase 'a law of chemistry' is wry.", "score": 3}])
    out, stats = validate_report(rep, ESSAY, set())
    a, b = out["analyses"]
    assert a["quote_ref"]["paragraph"] == 2 and a["quote"] == "tested it with forty-two pots of rice"
    assert not b.get("quote_ref")  # not in the essay: never anchored
    assert stats["analyses_anchored"] == 1


@pytest.mark.parametrize("text, issue", [
    ("We would of won.", "'would of' should be 'would have'"),
    ("I think their are three.", "'their' where 'there' is meant"),
    ("It wasnt fair.", "Missing apostrophe (wasn't)"),
    ("Its got a crack.", "'its' where 'it's'"),
    ("It took forty two tries.", "Compound number needs a hyphen"),
    ("I learned alot.", "'alot' should be 'a lot'"),
])
def test_common_errors_are_flagged(text, issue):
    assert any(m["issue"].startswith(issue) for m in analyze(text)["mechanics"])


def test_common_error_flags_skip_correct_usage():
    clean = "Its handle broke. Their car is red. It took forty-two tries. I would have gone. The dog wagged its tail; there are three."
    assert analyze(clean)["mechanics"] == []


SPARSE = ("Something changed the summer before tenth grade. My family was different after that.\n\n"
          "Then I started going on long walks in the evenings.\n\nI am more patient now.\n\nThat is why I want to study psychology.")


def test_question_presupposing_a_person_not_in_the_essay_is_dropped():
    # A real failure: the model asked about "the patient" in an essay with no patient ("patient" there is an adjective).
    rep = base_report(line_comments=[{"quote": "Then I started going on long walks in the evenings.", "observation": "P2 says the walks happened but not what they did for you.",
                                      "effect": "The turn to psychology feels unexplained.", "priority": "important", "suggestion": "",
                                      "question": "What did the patient actually say to you?"}])
    out, stats = validate_report(rep, SPARSE, set())
    assert "patient" not in (out["line_comments"][0].get("question") or "")
    assert stats["questions_dropped"] == 1


def test_recommendation_example_that_invents_an_event_is_removed():
    # A real failure: "e.g., 'One evening, I saw a child struggling with a toy...'" in an essay with no such moment.
    rep = base_report(recommendations=[{"action": "In P2, add a specific moment from the walk that led to insight (e.g., 'One evening, I saw a child struggling with a toy and realized how patience helps')",
                                        "rationale": "Shows the change instead of stating it.", "priority": "important", "source_ids": []}])
    out, stats = validate_report(rep, SPARSE, set())
    assert out["recommendations"][0]["action"] == "In P2, add a specific moment from the walk that led to insight"
    assert stats["examples_withheld"] == 1


def test_examples_built_from_the_students_words_are_kept():
    rep = base_report(recommendations=[{"action": "In P2, end on the walks themselves, e.g. 'I walked until it got dark.'",
                                        "rationale": "", "priority": "optional", "source_ids": []}])
    out, stats = validate_report(rep, SPARSE + " I walked until it got dark.", set())
    assert "I walked until it got dark" in out["recommendations"][0]["action"] and stats["examples_withheld"] == 0


def test_people_the_essay_mentions_are_not_flagged():
    from app.analysis.grounding import invented_referents
    assert invented_referents("Ask what the patient said.", "The patient in room four never spoke.") == []
    assert invented_referents("What did your coach say?", "Mom drove me to practice.") == ["coach"]
    assert invented_referents("Name the field you want.", "I like biology.") == []


def test_referent_licensed_by_a_related_word_is_not_flagged():
    from app.analysis.grounding import invented_referents

    essay = "It has also changed how I listen in class. My mother still laughs about it."
    assert invented_referents("P6 links growth to classroom behavior and to her mom.", essay) == []
    assert invented_referents("Name the coach who pushed you.", essay) == ["coach"]


def test_score_inherits_low_confidence_of_its_analysis():
    rep = base_report(analyses=[{"dimension": "reflection", "assessment": "P2 ties the growth to her coach's advice.", "score": 4},
                                {"dimension": "voice", "assessment": "The image 'tested it with forty-two pots of rice' is concrete.", "score": 3}])
    out, _ = validate_report(rep, ESSAY, set())
    by = {s["dimension"]: s for s in out["scores"]}
    assert by["reflection"]["confidence"] == "low" and by["reflection"]["confidence_reasons"]
    assert by["voice"]["confidence"] != "low"


def test_correction_that_rewrites_with_words_from_elsewhere_is_not_minimal():
    q = "I know that small, unannounced kindnesses, a door unlocked at 6:45, are how a lot of the world actually runs."
    c = "I know that small, unannounced kindnesses, like Mr. Oyelaran unlocking the library door at 6:45, are how a lot of the world actually runs."
    assert not correction_is_minimal(q, c)
    assert correction_is_minimal("We would of won the game.", "We would have won the game.")
    assert correction_is_minimal("I think their are three reasons.", "I think there are three reasons.")


def test_a_rewrite_may_not_repeat_the_next_sentence_but_may_be_shorter():
    text = ("At the hospital, I did many different tasks. I helped the nurses, talked to patients, and made sure everyone was comfortable.\n\n"
            "In conclusion, my time at the hospital was a life-changing experience that shaped who I am today.")
    notes = [{"quote": "At the hospital, I did many different tasks.", "observation": "The sentence lists tasks without describing them.", "effect": "It feels like a resume list.",
              "suggestion": "I helped the nurses, talked to patients, and made sure everyone was comfortable.", "question": "", "priority": "important"},
             {"quote": "In conclusion, my time at the hospital was a life-changing experience that shaped who I am today.", "observation": "'In conclusion' belongs to school reports.",
              "effect": "It makes the ending stiff.", "suggestion": "My time at the hospital shaped who I am today.", "question": "", "priority": "optional"}]
    report = ReviewReport(verdict="v", readiness={"level": "needs_revision", "explanation": ""}, line_comments=notes)
    out, _ = finish(report, text, set(), "", MODES["comprehensive"], [])
    first, second = out["line_comments"]
    assert first["suggestion"] == "" and first["question"]  # accepting it would have put the same sentence there twice
    assert second["suggestion"] == "My time at the hospital shaped who I am today."


def test_a_choice_is_not_an_error():
    """The first three were made up by the hosted model on 2026-12-22, for sentences without a fault."""
    text = "By spring it had forty-one entries. My grandmother read it one evening and added a forty-second, one of her own. I should of asked. She was their, too."
    made_up = [("forty-one", "41", "In many styles, numbers over ten are written as numerals, though this is a stylistic choice."),
               ("forty-second, one of her own", "forty-second—one of her own.", "A dash or colon would better connect these related thoughts than a comma."),
               ("one of her own", "one of her own.", "Missing punctuation at the end of the sentence."),
               ("forty-one entries", "41 entries", "Use numerals.")]
    real = [("I should of asked", "I should have asked.", "'Should have', not 'should of'."), ("She was their", "She was there", "Homophone error.")]
    report = ReviewReport(verdict="v", readiness={"level": "needs_revision", "explanation": ""}, corrections=[dict(zip(("quote", "corrected", "explanation"), c)) for c in made_up + real])
    out, _ = finish(report, text, set(), "", MODES["comprehensive"], [])
    assert [(c["quote"], c["corrected"]) for c in out["corrections"]] == [("I should of asked", "I should have asked"), ("She was their", "She was there")]


def test_style_explanations_are_not_corrections():
    from app.analysis.grounding import is_style_explanation
    assert is_style_explanation("The original sentence is too vague and lacks specificity.")
    assert not is_style_explanation("'would of' should be 'would have'.")
    assert not is_style_explanation("Subject-verb agreement: 'data' here takes 'were'.")


def test_unclosed_proposed_quote_is_still_checked():
    from app.analysis.grounding import inner_quotes, strip_invented_examples
    rec = "In P3, add a line such as 'One night my coach Dana drove me to the regional final in Denver"
    assert inner_quotes(rec) == [("One night my coach Dana drove me to the regional final in Denver", True)]
    text, removed = strip_invented_examples(rec, "I started going on long walks in the evenings.")
    assert removed == 1 and "Dana" not in text


def test_template_and_repeated_questions_are_removed():
    q = "What was actually said, seen, or decided at this moment?"
    rep = base_report(line_comments=[
        {"quote": "tested it with forty-two pots of rice", "comment": "", "observation": "P2 lists the trials but not what changed.", "effect": "The reader can't see the turning point.", "question": q, "suggestion": "", "priority": "important"},
        {"quote": "tested it with forty-two pots of rice", "comment": "", "observation": "P2 gives a count without a result.", "effect": "The number carries no stakes.", "question": "Which of the forty-two pots finally worked?", "suggestion": "", "priority": "important"},
    ])
    out, stats = validate_report(rep, ESSAY, set())
    assert all(TEMPLATE not in (c.get("question") or "") for c in out["line_comments"] for TEMPLATE in ["actually said, seen"])
    assert stats["questions_repeated"] == 1


def test_requirement_cannot_be_met_while_a_critique_says_it_is_missing():
    rep = base_report(
        weaknesses=[{"point": "The essay lacks any specific academic resource at Hollis, which the prompt requires.", "quote": "", "priority": "critical"}],
        prompt_analysis={"central_question": "Why Hollis?", "requirements": [
            {"requirement": "Describe one specific academic resource at Hollis you would use", "addressed": "yes", "evidence_quote": ""},
            {"requirement": "Connect it to your past experience", "addressed": "yes", "evidence_quote": ""}]})
    out, stats = validate_report(rep, ESSAY, set(), context="Why are you interested in Hollis?")
    a, b = out["prompt_analysis"]["requirements"]
    assert a["addressed"] == "partly" and a["note"]
    assert b["addressed"] == "yes"
    assert stats["requirements_contradicted"] == 1


def test_verdict_sentence_with_an_invented_setting_is_removed():
    rep = base_report(verdict="A quiet reflection on life in a small town. The P2 detail about forty-two pots of rice is concrete.")
    out, stats = validate_report(rep, ESSAY, set())
    assert "small town" not in out["verdict"] and "forty-two pots" in out["verdict"]
    assert stats["verdict_sentences_removed"] == 1


def test_rule_fixes_only_for_unambiguous_errors():
    from app.analysis.text_stats import rule_fix
    assert rule_fix("Would of") == "Would have"
    assert rule_fix("forty two") == "forty-two"
    assert rule_fix("wasnt") == "wasn't" and rule_fix("alot") == "a lot" and rule_fix("their are") == "there are"
    assert rule_fix("its a") is None and rule_fix("cant") is None and rule_fix("wont") is None


def test_an_essay_about_a_college_can_be_told_that_it_names_no_professor():
    essay, college = "Hollis would be the perfect place for me.", "Why Hollis? Hollis University (fictional) (college)"
    assert invented_referents("P4 names no professor, library or lab at Hollis.", essay, college) == []
    assert invented_referents("Which professor or mentor would you work with?", essay, college) == []
    assert invented_referents("Say what the professor taught you, and what your old mentor said.", essay, college) == ["professor", "mentor"]
    assert invented_referents("P4 names no professor.", essay) == ["professor"] and invented_referents("P4 names no coach.", essay, college) == ["coach"]


def test_rules_list_every_error_they_find_and_finish_what_the_model_began():
    """Seen on 2026-12-22: six corrections were the limit, so "forty two" and "sixty one" were never shown."""
    from app.analysis.engine import add_rule_corrections
    text = "In my building their are forty two units. " + " ".join(f"I counted {n} two steps." for n in ("twenty", "thirty", "fifty", "sixty", "seventy", "eighty", "ninety"))
    span = {"start": 15, "end": text.index("."), "paragraph": 1}
    model = {"quote": text[15:span["end"]], "corrected": "there are forty two units", "explanation": "Use there for existence", "quote_ref": span}
    result, stats = {"corrections": [model]}, {}
    add_rule_corrections(result, text, analyze(text)["mechanics"], MODES["comprehensive"], stats)
    assert text[15:20] == "their" and result["corrections"][0]["corrected"] == "there are forty-two units"
    assert result["corrections"][0]["explanation"] == "Use there for existence. Compound number needs a hyphen."
    assert len(result["corrections"]) == 8 > MODES["comprehensive"]["corrections"][1] and stats == {"rule_corrections_merged": 1, "rule_corrections_added": 7}


def test_rule_corrections_fill_gaps_the_model_left_without_duplicating():
    from app.analysis.engine import add_rule_corrections
    text = "We would of won. It took forty two tries.\n\nI learned alot."
    mech = analyze(text)["mechanics"]
    a = text.index("would of")
    result = {"corrections": [{"quote": "would of", "corrected": "would have", "explanation": "x",
                               "quote_ref": {"start": a, "end": a + 8, "text": "would of", "paragraph": 1}}]}
    stats = {}
    add_rule_corrections(result, text, mech, MODES["grammar"], stats)
    fixes = [(c["quote"], c["corrected"], c.get("source")) for c in result["corrections"]]
    assert fixes == [("would of", "would have", None), ("forty two", "forty-two", "rule"), ("alot", "a lot", "rule")]
    assert result["corrections"][2]["quote_ref"]["paragraph"] == 2 and stats["rule_corrections_added"] == 2
    none = {"corrections": []}
    add_rule_corrections(none, text, mech, MODES["structural"], {})
    assert none["corrections"] == []  # modes that give no corrections get none


def test_leaked_schema_fragments_and_off_mode_dimensions_are_removed():
    from app.analysis.engine import tidy_report
    result = {"recommendations": [
        {"action": "In P3, correct 'a glue gun that Mr. Haddad insisted was 'scores': 2", "rationale": "", "priority": "important"},
        {"action": "In P3, correct 'a glue gun that Mr. Haddad insisted was ''", "rationale": "", "priority": "important"},
        {"action": "In P4, end on what you now do when a neighbour knocks.", "rationale": "Shows the change.", "priority": "important"}],
        "analyses": [{"dimension": "transition", "assessment": "a"}, {"dimension": "Grammar and punctuation", "assessment": "b"},
                     {"dimension": "structure", "assessment": "c"}, {"dimension": "weather", "assessment": "d"}],
        "scores": [{"dimension": "prompt fulfillment", "score": 3}]}
    stats = {}
    tidy_report(result, MODES["comprehensive"], stats)
    assert [r["action"][:5] for r in result["recommendations"]] == ["In P4"] and stats["malformed_dropped"] == 2
    assert [a["dimension"] for a in result["analyses"]] == ["structure"]  # duplicate, unknown and not asked for in this mode: dropped
    grammar = {"analyses": [{"dimension": "Grammar and punctuation", "assessment": "b"}, {"dimension": "structure", "assessment": "c"}], "scores": [], "recommendations": []}
    tidy_report(grammar, MODES["line_by_line"], {})
    assert [a["dimension"] for a in grammar["analyses"]] == ["technical"]
    assert result["scores"] == [] and stats["off_mode_dimensions"] == 4
    pc = {"scores": [{"dimension": "prompt fulfillment", "score": 3}], "analyses": []}
    tidy_report(pc, MODES["prompt_compliance"], {})
    assert pc["scores"][0]["dimension"] == "prompt_fulfillment"


def test_corrections_that_swap_meaning_or_decapitalise_are_rejected():
    assert not correction_is_minimal("It has made me a worse fiction writer", "It has made me a better writer")
    for q, c in [("would of", "would have"), ("cities has", "cities have"), ("recieve", "receive"), ("me and him went", "he and I went")]:
        assert correction_is_minimal(q, c), q
    essay = "The drawer was full. A man in a hospital badge came in.\n\nHe left."
    rep = base_report(corrections=[{"quote": "A man in a hospital badge", "corrected": "a man in a hospital badge", "explanation": "Capitalisation."}])
    out, stats = validate_report(rep, essay, set())
    assert out["corrections"] == [] and stats["corrections_rejected"] == 1


def test_thin_analyses_are_dropped_and_rules_override_conflicting_fixes():
    from app.analysis.engine import add_rule_corrections
    rep = base_report(analyses=[{"dimension": "voice", "assessment": "Entire draft", "score": 4},
                                {"dimension": "specificity", "assessment": "P2's 'forty-two pots of rice' is concrete and precise.", "score": 4}])
    out, stats = validate_report(rep, ESSAY, set())
    assert [s["dimension"] for s in out["scores"]] == ["specificity"] and stats["empty_analyses_dropped"] == 1
    text = "I think their are three."
    a = text.index("their are")
    result = {"corrections": [{"quote": "their are", "corrected": "their is", "explanation": "agreement",
                               "quote_ref": {"start": a, "end": a + 9, "text": "their are", "paragraph": 1}}]}
    st = {}
    add_rule_corrections(result, text, analyze(text)["mechanics"], MODES["grammar"], st)
    assert [(c["corrected"], c["source"]) for c in result["corrections"]] == [("there are", "rule")] and st["rule_corrections_overrode"] == 1


@pytest.mark.parametrize("note, essay, found", [
    ("Only 20% of this is reflection.", "I baked bread.", "20%"),
    ("Aim for 60–75% reflection.", "I baked bread.", "60–75%"),
    ("Fewer than 1 in 100 essays do this.", "I baked bread.", "1 in 100"),
    ("The 40 percent you mention needs a face.", "Attendance rose by 40%.", ""),
    ("P1 in 40 words would be enough.", "I baked bread.", ""),
    ("Cut paragraph 1 in 40 words or fewer.", "I baked bread.", ""),
    ("You name 3 lessons in 2 sentences.", "I baked bread.", ""),
])
def test_figures_the_essay_never_gives_are_noticed(note, essay, found):
    from app.analysis.grounding import foreign_figure
    assert foreign_figure(note, essay) == found


def test_unsourced_figures_never_reach_the_student():
    from app.analysis.engine import finish
    text = "I bake bread before school. The oven is older than I am. On Mondays I burn the first loaf and eat it anyway."
    report = ReviewReport.model_validate({
        "verdict": "Your essay is about baking before school. Only 1 in 100 essays stand out. The burnt loaf is its best moment.",
        "readiness": {"level": "needs_revision", "explanation": "P1 needs a turn. About 75% should be reflection."},
        "strengths": [{"quote": "I burn the first loaf and eat it anyway", "point": "Eating the burnt loaf shows stubbornness without naming it."}],
        "changes": [{"quote": "The oven is older than I am", "problem": "P1 names the old oven and then drops it.", "fix": "In P1, let the old oven explain why the first loaf burns.", "source_ids": []},
                    {"quote": "I bake bread before school", "problem": "Only 10% of P1 says what baking before school means to you.", "fix": "In P1, say what the quiet before school gives you.", "source_ids": []}],
    })
    result, stats = finish(report, text, set(), "", MODES["comprehensive"], [])
    assert result["verdict"] == "Your essay is about baking before school. The burnt loaf is its best moment."
    assert result["readiness"]["explanation"] == "P1 needs a turn."
    assert "10%" not in str(result) and stats["figures_dropped"] >= 1 and "old oven" in str(result)


def test_a_stock_remark_is_not_saved_by_a_standard_question():
    """Written by the local model on 2026-12-22 about a short sentence that works."""
    text = "One Saturday a man came in with a prescription. The dose was wrong. I had already counted all thirty tablets."
    report = ReviewReport.model_validate({
        "verdict": "Your essay is about a mistake you nearly made at the counter, and the thirty tablets are its best detail.",
        "readiness": {"level": "needs_revision", "explanation": "The moment is there but your part in it is not."},
        "line_comments": [
            {"quote": "The dose was wrong.", "observation": "This is a simple statement of fact.", "effect": "It is functional but lacks immediate impact.", "suggestion": "The dose was a shocking and dangerous disaster for the frightened girl.", "question": ""},
            {"quote": "I had already counted all thirty tablets.", "observation": "This is a simple statement, but 'already' admits you missed the wrong dose.", "effect": "The reader wants your reaction.", "suggestion": "", "question": "What did you do with the thirty tablets when she picked up the phone?"}]})
    result, stats = validate_report(report, text, set(), "")
    assert [c["quote"] for c in result["line_comments"]] == ["I had already counted all thirty tablets."] and stats["generic_dropped"] == 1


def test_one_person_or_place_in_the_plural_is_the_same_one():
    """Seen on 2026-12-22: "a nurse" was called an invention in an essay about "the nurses", and the student lost the advice."""
    from app.analysis.grounding import SINGULAR, invented_referents
    for said, one in SINGULAR.items():
        for wrote in (w for w, o in SINGULAR.items() if o == one):
            assert invented_referents(f"Describe the {said} there.", f"I still see the {wrote} in front of me.") == []
    assert invented_referents("Describe one of the nurses.", "I swept the floor.") == ["nurse"]
    assert invented_referents("You met your customers with patience.", "Strangers came to the counter of the laundromat.") == []
    assert invented_referents("Name the coach and the church.", "Our team lost.") == ["coach", "church"]


def test_words_of_one_family_have_one_root():
    from app.analysis.grounding import _stem
    for family in ("nurse nurses", "library libraries", "place places placed placing", "carry carries carried", "hope hopes hoped hoping", "class classes", "box boxes",
                   "church churches", "quick quickly", "story stories", "make makes making", "note notes noted noting", "house houses", "sibling siblings", "cat cats"):
        assert len({_stem(w) for w in family.split()}) == 1, family
    assert len({_stem(w) for w in "place plan plant plane plate play".split()}) == 5  # "plan" and "plane" are taken for one: that only makes MARGIN trust a word too much
