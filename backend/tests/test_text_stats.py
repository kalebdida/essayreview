from app.analysis.text_stats import analyze, html_to_text, locate_quote, sentences, word_count


def test_word_count_rules():
    assert word_count("") == 0
    assert word_count("Hello, world!") == 2
    assert word_count("state-of-the-art isn't 3.5 hard") == 5  # hyphenated & contractions count once; 3.5 -> 3, 5
    assert word_count("  spaced   out\n\nwords ") == 3
    assert word_count("café naïve résumé") == 3
    assert word_count("— — —") == 0


def test_html_to_text_preserves_paragraphs():
    t = html_to_text("<p>One &amp; two.</p><p>Three<br>four</p>")
    assert t == "One & two.\n\nThree\nfour"


def test_sentences_handle_abbreviations():
    s = sentences("Dr. Lee arrived. She smiled! Did it work? Yes.")
    assert [x["text"] for x in s] == ["Dr. Lee arrived.", "She smiled!", "Did it work?", "Yes."]


def test_cliches_and_limits():
    a = analyze("Ever since I was young I liked maps. It changed my life.", word_limit=10)
    phrases = {c["phrase"].lower() for c in a["cliches"]}
    assert {"ever since i was young", "changed my life"} <= phrases
    assert a["word_limit"]["state"] == "over" and a["word_limit"]["over_by"] == 2


def test_locate_quote_exact_fuzzy_and_absent():
    text = "I said “hello” to   the\nteacher. Then I left."
    assert locate_quote(text, "Then I left.") == (text.index("Then"), len(text))
    loc = locate_quote(text, 'I said "hello" to the teacher.')
    assert loc and text[loc[0]:loc[1]].startswith("I said") and text[loc[0]:loc[1]].endswith("teacher.")
    assert locate_quote(text, "I said goodbye") is None
    assert locate_quote(text, "") is None
