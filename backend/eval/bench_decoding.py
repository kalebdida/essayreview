"""Measure raw decoding speed under different output constraints (no essay text is stored).

Usage (from backend/): python -m eval.bench_decoding --model qwen3:4b --tokens 400
Compares tokens/second for: the review JSON schema (constrained decoding), Ollama's generic "json" mode, and no
format constraint, using the same review prompt. Results go to data/perf/."""
import argparse
import asyncio
import json
import time
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import httpx

from app.analysis.modes import MODES
from app.analysis.modes import MODES
from app.analysis.prompts import build_prompts
from app.analysis.schema import ollama_schema
from app.analysis.text_stats import analyze
from app.config import get_settings

FIX = Path(__file__).parent / "fixtures" / "suite.json"


async def one(c, model, system, user, fmt, tokens):
    body = {"model": model, "stream": False, "think": False, "keep_alive": "30m",
            "options": {"temperature": 0, "seed": 1, "num_predict": tokens, "num_ctx": get_settings().llm_num_ctx},
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    if fmt is not None:
        body["format"] = fmt
    t0 = time.perf_counter()
    r = (await c.post(f"{get_settings().ollama_url}/api/chat", json=body)).json()
    return {"wall_s": round(time.perf_counter() - t0, 1), "output_tokens": r.get("eval_count"), "gen_s": round(r.get("eval_duration", 0) / 1e9, 1),
            "tok_per_s": round(r.get("eval_count", 0) / (r.get("eval_duration", 1) / 1e9), 2),
            "prompt_tokens": r.get("prompt_eval_count"), "prompt_s": round(r.get("prompt_eval_duration", 0) / 1e9, 1)}


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="qwen3:4b")
    ap.add_argument("--tokens", type=int, default=400)
    ap.add_argument("--fixture", default="strong_ps")
    a = ap.parse_args()
    fx = next(f for f in json.loads(FIX.read_text()) if f["id"] == a.fixture)
    essay = SimpleNamespace(category=fx["category"], essay_type=fx["essay_type"], word_limit=fx.get("word_limit"), institution="", prompt="",
                            intended_major="", context="", research_notes="")
    system, user = build_prompts(mode="comprehensive", essay=essay, text=fx["text"], stats=analyze(fx["text"], 650), refs=[], principles=[])
    variants = {"schema": ollama_schema(MODES["comprehensive"], False), "json": "json", "none": None}
    out = {}
    async with httpx.AsyncClient(timeout=None) as c:
        await one(c, a.model, "Say OK.", "OK", None, 2)  # load the model so load time isn't counted
        for name, fmt in variants.items():
            out[name] = await one(c, a.model, system, user, fmt, a.tokens)
            print(name, out[name], flush=True)
    d = get_settings().data_dir / "perf"
    d.mkdir(exist_ok=True)
    p = d / f"{datetime.now().strftime('%Y%m%d-%H%M%S')}-decoding-{a.model.replace(':', '_')}.json"
    p.write_text(json.dumps({"model": a.model, "tokens": a.tokens, "results": out}, indent=1))
    print("wrote", p)


if __name__ == "__main__":
    asyncio.run(main())
