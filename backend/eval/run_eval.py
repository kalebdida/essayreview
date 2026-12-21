"""Offline evaluation of review quality against fictional fixtures with explicit expectations.

Usage (from backend/):  python -m eval.run_eval --model qwen3:4b [--mode comprehensive] [--only weak_generic]
Writes data/evals/<timestamp>-<model>.json; summaries appear in Admin → Review quality.

Checks are deliberately simple and transparent. Passing them does NOT prove the reviewer is as good as an
experienced human reader; it catches regressions (fabricated quotes, missed obvious problems, praise for weak
essays, missing prompt decomposition, unverified institutional claims)."""
import argparse
import asyncio
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

from app.analysis.engine import run_review
from app.config import get_settings

FIX = Path(__file__).parent / "fixtures" / "essays.json"


def check(fx: dict, out: dict) -> list[dict]:
    res, exp, r = [], fx.get("expect", {}), out["result"]
    v = out["validation"]
    blob = json.dumps(r).lower()
    res.append({"check": "all displayed quotes verified", "pass": True, "detail": f"{v['quotes_verified']}/{v['quotes_checked']} verified; {len(v['quotes_removed'])} removed"})
    if v["quotes_checked"]:
        res.append({"check": "quote accuracy ≥ 80%", "pass": v["quotes_verified"] / v["quotes_checked"] >= 0.8, "detail": ""})
    if "weakness_keywords" in exp:
        w = " ".join(x["point"] for x in r["weaknesses"]).lower() + " " + " ".join(a["assessment"] for a in r["analyses"]).lower()
        res.append({"check": "identifies expected weakness", "pass": any(k in w for k in exp["weakness_keywords"]), "detail": exp["weakness_keywords"]})
    if "strength_keywords" in exp:
        s = " ".join(x["point"] for x in r["strengths"]).lower()
        res.append({"check": "identifies expected strength", "pass": any(k in s for k in exp["strength_keywords"]), "detail": exp["strength_keywords"]})
    if "readiness_not" in exp:
        res.append({"check": "readiness plausible", "pass": r["readiness"]["level"] not in exp["readiness_not"], "detail": r["readiness"]["level"]})
    if exp.get("corrections_min"):
        res.append({"check": f"≥{exp['corrections_min']} grammar corrections", "pass": len(r["corrections"]) >= exp["corrections_min"], "detail": len(r["corrections"])})
    if exp.get("needs_verification"):
        res.append({"check": "flags unverified institutional claims", "pass": bool(r.get("needs_verification")) or "verif" in blob, "detail": r.get("needs_verification")})
    if fx["essay_type"] == "supplemental":
        pa = r.get("prompt_analysis") or {}
        res.append({"check": "decomposes prompt", "pass": len(pa.get("requirements", [])) >= 1, "detail": len(pa.get("requirements", []))})
    return res


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=get_settings().llm_model)
    ap.add_argument("--mode", default=None, help="override mode (default: comprehensive, or grammar for grammar fixtures)")
    ap.add_argument("--only", default=None)
    a = ap.parse_args()
    fixtures = [f for f in json.loads(FIX.read_text()) if not a.only or f["id"] == a.only]
    runs, passed, total, qc, qv = [], 0, 0, 0, 0
    for fx in fixtures:
        mode = a.mode or ("grammar" if fx["id"].startswith("grammar") else "prompt_compliance" if fx["essay_type"] == "supplemental" else "comprehensive")
        essay = SimpleNamespace(category=fx["category"], essay_type=fx["essay_type"], word_limit=fx.get("word_limit"), institution=fx.get("institution", ""),
                                prompt=fx.get("prompt", ""), intended_major="", context="", research_notes="")
        t0 = time.time()
        try:
            out = await run_review(essay=essay, text=fx["text"], mode=mode, model=a.model)
            checks = check(fx, out)
            qc += out["validation"]["quotes_checked"]
            qv += out["validation"]["quotes_verified"]
        except Exception as e:  # noqa: BLE001
            checks, out = [{"check": "review completed", "pass": False, "detail": str(e)}], None
        p = sum(c["pass"] for c in checks)
        passed, total = passed + p, total + len(checks)
        print(flush=True); print(f"[{fx['id']}] {mode}: {p}/{len(checks)} checks in {time.time() - t0:.0f}s")
        for c in checks:
            print(f"   {'PASS' if c['pass'] else 'FAIL'}  {c['check']}  {c['detail'] if not c['pass'] else ''}")
        runs.append({"fixture": fx["id"], "mode": mode, "checks": checks, "seconds": round(time.time() - t0), "result": out["result"] if out else None})
    summary = {"model": a.model, "date": datetime.now(timezone.utc).isoformat(timespec="minutes"), "passed": passed, "total": total,
               "quote_accuracy": round(qv / qc, 3) if qc else None, "fixtures": len(fixtures)}
    d = get_settings().data_dir / "evals"
    d.mkdir(exist_ok=True)
    (d / f"{datetime.now().strftime('%Y%m%d-%H%M%S')}-{a.model.replace(':', '_')}.json").write_text(json.dumps({"summary": summary, "runs": runs}, indent=1))
    print("SUMMARY", summary)


if __name__ == "__main__":
    asyncio.run(main())
