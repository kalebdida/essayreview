"""Taking the text out of a book: its chapters, the lines that repeat on every page, words cut at the end of a line."""
import pymupdf

from app.knowledge.chunk import chunk_blocks, skippable
from app.knowledge.extract import Block, Extracted, _pieces, clean_blocks, extract

SENTENCES = [f"Number {i} of these made-up sentences says that a small true detail does more than a large claim." for i in range(1, 400)]


def _book(pages: list[list[tuple[float, float, list[str]]]]) -> Extracted:
    """Pages of (height on the page, letter size, lines)."""
    doc = pymupdf.open()
    for page in pages:
        p = doc.new_page(width=612, height=792)
        for y, size, lines in page:
            p.insert_text((72, y), lines, fontsize=size)
    return clean_blocks(extract(doc.tobytes(), ".pdf"))


def _titles(ex: Extracted) -> list[str]:
    return [b.heading for b in ex.blocks if b.heading]


def _running(n: int) -> list[tuple[float, float, list[str]]]:
    return [(46, 12, ["WRITE LIKE YOURSELF"]), (738, 12, [f"COPYRIGHT 2017 BY NOBODY IN PARTICULAR  {n}"])]


def test_a_running_line_in_big_letters_is_not_the_title_of_every_page():
    """A real book was skipped from beginning to end this way: its copyright line stood under each page in bigger letters than the text."""
    contents = ["Table of Contents", " ", "Introduction", " ", "Chapter 1:  Begin Small", " ", "Chapter 2:  Stop Early", " ", "Chapter 3:  Cut", " "]
    starts = {3: "Introduction", 4: "Chapter 1:  Begin Small", 6: "Chapter 2:  Stop Early", 8: "Chapter 3:  Cut"}
    pages = [[(90, 10, contents)]] + [[(90, 10, ([starts[n], " "] if n in starts else []) + SENTENCES[n * 30:n * 30 + 30])] for n in range(2, 11)]
    ex = _book([_running(n) + page for n, page in enumerate(pages, 1)])
    assert _titles(ex) == ["Table of Contents", *starts.values()] and any("Removed 20 repeated" in w for w in ex.warnings)
    chunks = chunk_blocks(ex.blocks)
    assert not any("COPYRIGHT" in c.text or "WRITE LIKE" in c.text for c in chunks)
    assert {c.section for c in chunks if not skippable(c.section)} == set(starts.values())
    text = " ".join(c.text for c in chunks)
    assert all(s in text for s in SENTENCES[60:330])  # and not a sentence is missing


def test_running_lines_with_the_page_number_go_and_numbered_titles_stay():
    ex = _book([[(46, 10, [f"{n + 12} Fifty Openings" if n % 2 else f"Chapter 2: Doubt {n + 12}"]), (120, 10, SENTENCES[n * 5:n * 5 + 5])] for n in range(1, 9)])
    assert not any("Fifty" in b.text or "Doubt" in b.text for b in ex.blocks)
    ex = _book([[(46, 16, [f"Essay {n}"]), (90, 10, SENTENCES[n * 5:n * 5 + 5])] for n in range(1, 9)])  # one essay a page, high up on it
    assert _titles(ex) == [f"Essay {n}" for n in range(1, 9)]


def test_a_title_and_the_text_below_it_are_told_apart():
    """In one book the contents page swallowed the introduction and the first chapter, because their titles stood in one block with the text."""
    text = [("You are hopeful, and you want to know how to begin.", 12.0), ("Begin with one morning.", 12.0)] * 3
    assert _pieces([("INTRODUCTION", 17.0), ("", 0), *text], 12) == [("INTRODUCTION", 1), (" ".join(t for t, _ in text), 0)]
    assert _pieces([("The story", 14.0), ("so far", 14.0), *text], 12)[0] == ("The story so far", 2)
    assert _pieces([("W", 40.0), ("hen you begin, begin small. " * 6, 12.0)], 12)[0][1] == 0  # one big letter isn't a title
    assert _pieces([("Part Two", 20.0), ("by nobody", 12.0)], 12) == [("Part Two", 1), ("by nobody", 0)]
    assert _pieces([("He never read the introduction", 12.0), ("Introduction", 12.0), ("of the book.", 12.0)], 12)[0][1] == 0  # not on its own
    ex = _book([[(100, 17, ["CONTENTS"]), (118, 11, ["Introduction", "Moments"])], [(100, 17, ["INTRODUCTION"]), (118, 11, SENTENCES[:20])]])
    assert _titles(ex) == ["CONTENTS", "INTRODUCTION"]


def test_words_cut_at_the_end_of_a_line_are_put_together_the_right_way():
    page = lambda *t: Extracted([Block(text=x, page=1) for x in t], page_count=1)  # noqa: E731
    mended = lambda *t: clean_blocks(page(*t)).blocks[-1].text  # noqa: E731
    divides = "An important detail, a remark, a sentence."
    assert mended(divides, "The impor- tant re- mark is self- made, and wonder- ful.") == "The important remark is self-made, and wonderful."
    assert mended("No word is ever divided here.", "A first- time, all- important, one- of- a- kind plan.") == "A first-time, all-important, one-of-a-kind plan."
    assert mended("x", "Short- and long-term, a black- and-white photo, 1990- 1995, a 16- year wait.") == "Short- and long-term, a black-and-white photo, 1990-1995, a 16-year wait."


def test_joined_letters_and_invisible_hyphens_do_not_hide_words_from_a_search():
    b = Block(text="The \ufb01rst dra\ufb00 re\ufb02ects a Step-\u00adby-\u00adStep, solar-\u00ad powered e\ufb03ciency\u200b.", page=1)
    assert b.text == "The first draff reflects a Step-by-Step, solar-powered efficiency."
    assert Block(text="x", heading="\ufb01nd it").heading == "find it" and Block(text="x").heading is None


def test_a_wrong_title_cannot_hide_a_whole_book():
    words = [Block(text=s, page=i // 20 + 1) for i, s in enumerate(SENTENCES)]
    for title in ("Contents", "Copyright 2017"):
        chunks = chunk_blocks([Block(text=title, heading=title, level=1), *words])
        assert len(chunks) > 20 and not any(skippable(c.section) for c in chunks)
    short = chunk_blocks([Block(text="Contents", heading="Contents", level=1), *words[:30], Block(text="Doubt", heading="Doubt", level=1), *words])
    assert [skippable(c.section) for c in short[:2]] == [True, True] and short[-1].section == "Doubt"
    parts = [[Block(text="Moments", heading="Moments", level=1)]] + [[Block(text=t, heading=t, level=2), *words[i * 100:i * 100 + 100]] for i, t in enumerate(["Copyright 1", "Copyright 2", "Copyright 3"])]
    assert {c.section for c in chunk_blocks([b for p in parts for b in p])} == {"Moments"}
