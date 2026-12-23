"""Two whole sentences joined by a comma: found where that is sure, and never where a comma is right."""
import time

import pytest

from app.analysis.engine import add_rule_corrections
from app.analysis.modes import MODES
from app.analysis.splices import comma_splices
from app.analysis.text_stats import SPLICE, analyze, sentences


def found(text):
    return [text[s["start"]:s["end"]] for s in comma_splices(sentences(text))]


@pytest.mark.parametrize("text", [
    "When it broke last spring, half the kids in the building stopped riding to school, I noticed because my little sister was one of them.",
    "Mr. Haddad finally lent the glue gun to the twins for a science project, he made them sign twice.",
    "My grandmother taught me to cook, she never used a recipe.",
    "I loved the smell of the workshop, it reminded me of my uncle.",
    "Everyone laughed at the mistake, I wanted to disappear.",
    "Last summer I worked at my aunt’s shop, it was the first time I earned money.",
    "In ninth grade I joined the debate club, it changed how I listen to people.",
    "My parents don't speak English well, I translate their letters.",
    "I was nervous about the speech, my hands were shaking.",
    "We planted forty trees behind the school, most of them died in the first winter.",
    "The hospital was full that week, nobody had slept.",
    "Swimming taught me patience, it also taught me how to lose.",
    "She told me to try again, I did.",
    "Our choir won a small prize, we had practised in a stairwell all winter.",
])
def test_two_sentences_joined_by_a_comma(text):
    assert len(found(text)) == 1


@pytest.mark.parametrize("text", [
    "When I was nine, I started writing stories about the owners.",
    "The day my father left, I was nine.",
    "In the winter he was unemployed, he learned to sew.",
    "Because my mother, my father, and my sister were away, I cooked.",
    "No matter how hard I tried, I could not solve it.",
    "Years later, I found the notebook in a box.",
    "Now I'm older, I understand why she kept the letters.",
    "I knew if I stopped, I would never start again.",
    "I realized that the day I left, I had lost something.",
    "I was so tired, I fell asleep at the table.",
    "With my brother asleep and my mother at work, I had the kitchen to myself.",
    "Thanks to the experience I had gained at the shop, I was asked to train the others.",
    "What surprised me was how wrong my stories had been.",
    # said, thought, put in between
    "The drawer was empty, I think.",
    "The library, it turned out, was closed on Mondays.",
    '"I don\'t know," he said, and he closed the door.',
    '"I am tired", he whispered.',
    'She said, "Take it, I don\'t need it anymore."',
    # figures of speech and series
    "I came, I saw, I conquered.",
    "He cooked, she cleaned, and I watched.",
    "It wasn't a hobby, it was a life.",
    "My kitchen is everyone's office, my table is everyone's desk.",
    # no second sentence, or no first one
    "We planted forty trees, most of them donated by the city.",
    "My hands covered in flour, I opened the door.",
    "My grandparents waited at the gate, he with a broken umbrella and she with a thermos.",
    "Never having swum that far before, my arms were one stroke away from giving up.",
])
def test_commas_that_are_right(text):
    assert found(text) == []


def test_the_mend_fits_the_text():
    text = "The Pump broke in May.\n\nMr. Haddad lent the glue gun to the twins for a science project, he made them sign twice."
    s, = comma_splices(sentences(text))
    assert (text[s["start"]:s["end"]], s["fix"]) == ("project, he made", "project. He made") and s["text"] == "project, he made"


def test_it_reaches_the_report_with_a_word_on_the_choice():
    text = "My grandmother taught me to cook, she never used a recipe. I would of asked her, but she was gone."
    mechanics, result, stats = analyze(text)["mechanics"], {"corrections": []}, {}
    add_rule_corrections(result, text, mechanics, MODES["comprehensive"], stats)
    splice, other = result["corrections"]
    assert (splice["quote"], splice["corrected"], splice["explanation"], splice["source"]) == ("cook, she never", "cook. She never", SPLICE, "rule")
    assert other["corrected"] == "would have"
    # the model mended the same words in another good way: that stays
    a, b = splice["quote_ref"]["start"], splice["quote_ref"]["end"]
    mine = {"quote": "cook, she never", "corrected": "cook; she never", "explanation": "Comma splice.", "quote_ref": {"start": a, "end": b, "text": "cook, she never", "paragraph": 1}}
    result = {"corrections": [mine]}
    add_rule_corrections(result, text, mechanics, MODES["comprehensive"], {})
    assert result["corrections"][0]["corrected"] == "cook; she never"


def test_nonsense_is_quick():
    for text in (", I am" * 20000, "I am here, he was there and " * 5000, "the day the day " * 9000 + ", I am here.", ("a b, my dog was " * 50 + ". ") * 150):
        start = time.perf_counter()
        assert len(comma_splices(sentences(text))) <= 12
        assert time.perf_counter() - start < 2
