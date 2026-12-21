"""Profile the review pipeline stage by stage on fictional fixtures. No essay text is written to the output.

Usage (from backend/):
  python -m eval.profile_review --model qwen3:4b --only strong_specific [--mode comprehensive] [--runs 1] [--label baseline]

Uses the configured database (MARGIN_DATABASE_URL) for retrieval, so run it against a seeded data directory to
include RAG. Writes data/perf/<timestamp>-<label>-<model>.json and prints a table."""
import argparse
import asyncio
import json
import platform
import time
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import httpx

from app.analysis.engine import run_review
from app.config import get_settings
from app.db import SessionLocal
from app.knowledge.retrieve import make_review_retriever

FIXTURE_FILES = [Path(__file__).parent / "fixtures" / n for n in ("essays.json", "suite.json")]


def hardware() -> dict:
    cpu = ""
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    import os
    mem = ""
    try:
        mem = f"{int(Path('/proc/meminfo').read_text().split()[1]) / 1e6:.1f} GB"
    except (OSError, ValueError, IndexError):
        pass
    return {"cpu": cpu or platform.processor(), "cores_visible": os.cpu_count(), "memory": mem, "gpu": "none (CPU inference)"}


async def unload(model: str):
    async with httpx.AsyncClient(timeout=30) as c:
        await c.post(f"{get_settings().ollama_url}/api/generate", json={"model": model, "keep_alive": 0})


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=get_settings().llm_model)
    ap.add_argument("--only", default=None, help="comma-separated fixture ids")
    ap.add_argument("--mode", default=None)
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--label", default="profile")
    ap.add_argument("--cold", action="store_true", help="unload the model before each run to measure load time")
    ap.add_argument("--no-rag", action="store_true")
    a = ap.parse_args()
    only = set(a.only.split(",")) if a.only else None
    allfx = [f for p in FIXTURE_FILES if p.exists() for f in json.loads(p.read_text())]
    fixtures = [f for f in allfx if not only or f["id"] in only]
    rows = []
    for fx in fixtures:
        mode = a.mode or fx.get("mode") or ("prompt_compliance" if fx["essay_type"] == "supplemental" else "comprehensive")
        essay = SimpleNamespace(category=fx["category"], essay_type=fx["essay_type"], word_limit=fx.get("word_limit"), institution=fx.get("institution", ""),
                                prompt=fx.get("prompt", ""), intended_major="", context="", research_notes="")
        for run in range(a.runs):
            if a.cold:
                await unload(a.model)
            db = SessionLocal()
            retr = None if a.no_rag else make_review_retriever(db)
            t0 = time.perf_counter()
            try:
                out = await run_review(essay=essay, text=fx["text"], mode=mode, model=a.model, retrieve=retr)
                tm = out["validation"]["timings"]
                err = None
            except Exception as e:  # noqa: BLE001
                out, tm, err = None, {}, f"{type(e).__name__}: {str(e)[:200]}"
            finally:
                db.close()
            total = int((time.perf_counter() - t0) * 1000)
            calls = tm.get("llm_calls", [])
            row = {"fixture": fx["id"], "mode": mode, "run": run + 1, "words": len(fx["text"].split()), "total_ms": total, "error": err,
                   "llm_calls": len(calls), "timings": tm,
                   "items": ({k: len(out["result"].get(k) or []) for k in ("strengths", "weaknesses", "analyses", "line_comments", "corrections", "recommendations", "scores")} if out else None),
                   # share of the report by section (characters of JSON), to see where output tokens go
                   "chars_by_section": ({k: len(json.dumps(out["result"].get(k))) for k in ("verdict", "readiness", "strengths", "weaknesses", "analyses", "line_comments",
                                                                                         "corrections", "recommendations", "prompt_analysis", "needs_verification")} if out else None)}
            rows.append(row)
            sm = lambda k: sum((c.get(k) or 0) for c in calls)  # noqa: E731
            print(f"[{fx['id']}/{mode} run {run + 1}] total {total / 1000:.1f}s | calls {len(calls)} | load {sm('load_ms') / 1000:.1f}s | "
                  f"prompt {sm('prompt_tokens')} tok in {sm('prompt_eval_ms') / 1000:.1f}s | output {sm('output_tokens')} tok in {sm('generation_ms') / 1000:.1f}s | "
                  f"retrieval {tm.get('retrieval_ms', 0) / 1000:.1f}s | validation {tm.get('validation_ms', 0)}ms" + (f" | ERROR {err}" if err else ""), flush=True)
            if row["chars_by_section"]:
                print("    items", row["items"], "| chars", row["chars_by_section"], flush=True)
    d = get_settings().data_dir / "perf"
    d.mkdir(exist_ok=True)
    out_path = d / f"{datetime.now().strftime('%Y%m%d-%H%M%S')}-{a.label}-{a.model.replace(':', '_')}.json"
    out_path.write_text(json.dumps({"label": a.label, "model": a.model, "hardware": hardware(), "settings": {
        "num_ctx": get_settings().llm_num_ctx, "max_output_tokens": get_settings().llm_max_output_tokens, "think": get_settings().llm_think},
        "rows": rows}, indent=1))
    print("wrote", out_path)


if __name__ == "__main__":
    asyncio.run(main())
