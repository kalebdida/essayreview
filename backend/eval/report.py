"""Turn stored eval result files into a markdown comparison.

Usage (from backend/): python -m eval.report data/evals/A.json data/evals/B.json [...] > ../docs/evals/RESULTS.md"""
import json
import sys
from pathlib import Path

from eval.run_eval import DIMENSIONS


def fmt(v, pct=False):
    if v is None:
        return "n/a"
    return f"{v * 100:.0f}%" if pct else f"{v:.2f}"


def main(paths: list[str]):
    data = [json.loads(Path(p).read_text()) for p in paths]
    names = [f"{d['summary']['model']}" + (f" ({d['summary'].get('label')}" + (", revalidated" if d["summary"].get("revalidated") else "") + ")"
                                            if d["summary"].get("label") else "") for d in data]
    print("| | " + " | ".join(names) + " |")
    print("|---|" + "---|" * len(data))
    rows = [("Essays completed", lambda s: f"{s['completed']}/{s['fixtures']}"), ("Overall score", lambda s: fmt(s["overall"])),
            ("Model quote accuracy", lambda s: fmt(s["quote_accuracy"], True)), ("Mean seconds per review", lambda s: str(s["mean_seconds"]))]
    for label, f in rows:
        print(f"| {label} | " + " | ".join(f(d["summary"]) for d in data) + " |")
    for dim in DIMENSIONS:
        print(f"| {dim.replace('_', ' ')} | " + " | ".join(fmt(d["summary"]["by_dimension"].get(dim)) for d in data) + " |")
    print()
    fixtures = []
    for d in data:
        for r in d["runs"]:
            if r["fixture"] not in fixtures:
                fixtures.append(r["fixture"])
    print("Per essay (overall score / seconds):\n")
    print("| Essay | " + " | ".join(names) + " |")
    print("|---|" + "---|" * len(data))
    for fx in fixtures:
        cells = []
        for d in data:
            r = next((x for x in d["runs"] if x["fixture"] == fx), None)
            if not r:
                cells.append("not run")
            elif not r.get("scores"):
                cells.append(f"failed ({r['seconds']}s)")
            else:
                cells.append(f"{fmt(r['scores']['overall'])} / {r['seconds']}s")
        print(f"| {fx} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main(sys.argv[1:])
