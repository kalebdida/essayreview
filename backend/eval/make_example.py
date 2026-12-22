"""Turn a review into a public example: python -m eval.make_example review.json NAME

review.json is the answer of GET /api/reviews/{id} for a review of an invented essay (eval/fixtures). Nothing in it is reworded. Left out is what was
consulted from the library (names, excerpts, references: they belong to their authors) and technical detail about the run.
tests/test_examples.py checks what ends up in frontend/src/examples."""
import json
import sys
from pathlib import Path

FOLDER = Path(__file__).resolve().parents[2] / "frontend" / "src" / "examples"
NOTES = ("weaknesses", "line_comments", "corrections", "strengths", "recommendations", "analyses", "scores")


def example(r: dict, name: str) -> dict:
    x = r["result"]
    return {
        "id": f"example-{name}", "status": "completed", "sources": [],
        **{k: r[k] for k in ("mode", "mode_label", "model", "duration_ms", "created_at", "reviewed_text", "glance")},
        "suggestions": [{k: s[k] for k in ("id", "original", "suggested", "kind", "start", "end")} | {"status": "pending"} for s in r["suggestions"]],
        "validation": {k: v for k, v in r["validation"].items() if k not in ("timings", "source_ids_removed", "questions_dropped") and v},
        "result": {**{k: x[k] for k in ("verdict", "readiness", "remembered", "needs_verification", "uncertain")}, "prompt_analysis": None,
                   **{key: [{k: v for k, v in n.items() if k != "source_ids"} for n in x.get(key) or []] for key in NOTES}},
    }


if __name__ == "__main__":
    review, name = sys.argv[1:3]
    path = FOLDER / f"{name}.json"
    path.write_text(json.dumps(example(json.loads(Path(review).read_text()), name), ensure_ascii=False, indent=1) + "\n")
    print(path)
