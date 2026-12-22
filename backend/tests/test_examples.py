"""The reviews that everyone may read without an account (frontend/src/examples)."""
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = sorted((ROOT / "frontend" / "src" / "examples").glob("*.json"))
INVENTED = {x["text"].strip() for x in json.loads((ROOT / "backend" / "eval" / "fixtures" / "suite.json").read_text())}


def parts(x):
    if isinstance(x, dict):
        yield x
        x = x.values()
    if isinstance(x, (list, type({}.values()))):
        for y in x:
            yield from parts(y)


def test_there_are_examples():
    assert len(EXAMPLES) >= 2


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.stem)
def test_an_example_is_about_an_invented_essay_and_every_quote_is_in_it(path):
    r = json.loads(path.read_text())
    text, seen = r["reviewed_text"], 0
    assert text.strip() in INVENTED
    for x in parts(r["result"]):
        ref = x.get("quote_ref")
        if ref and ref.get("start") is not None:
            seen += 1
            assert text[ref["start"]:ref["end"]] == x["quote"]
            assert text[:ref["start"]].count("\n\n") + 1 == ref["paragraph"]
    for s in r["suggestions"]:
        assert text[s["start"]:s["end"]] == s["original"]
    assert seen >= 5 and r["result"]["verdict"] and r["result"]["recommendations"]


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.stem)
def test_an_example_holds_nothing_from_the_library(path):
    r = json.loads(path.read_text())
    assert r["sources"] == []
    for x in parts(r):
        assert not {"source_ids", "excerpt", "document_id", "chunk_id", "author"} & x.keys()
    assert not {k for k in r if k in ("user_id", "essay_id", "error", "trace")}
