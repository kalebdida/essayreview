"""Repeatable evaluation of review quality on fictional essays with explicit expectations.

Usage (from backend/):
  python -m eval.run_eval --model qwen3:4b                         # full suite (fixtures/suite.json)
  python -m eval.run_eval --model qwen3:1.7b --only strong_ps,generic_ps
  python -m eval.run_eval --model qwen3:4b --mode grammar --only grammar_weak_ideas
  python -m eval.run_eval --model qwen3:4b --rag --label with-kb   # same, retrieving from your knowledge base
  python -m eval.run_eval --resume data/evals/<file>.json ...      # continue an interrupted run
  python -m eval.run_eval --rescore data/evals/<file>.json         # re-score stored outputs without a model
  python -m eval.run_eval --rescore <file> --revalidate             # ...after applying the current validator to them

Writes data/evals/<timestamp>-<model>.json with the full validated output of every review, so results can be
re-read, re-scored, and compared across models and code versions.

What the scores are: transparent heuristics over the validated report (keyword and passage-overlap checks
against expectations written for each fixture). They catch regressions such as fabricated quotes, invented
details in rewrites, missed obvious problems, criticism of passages that work, and generic comments. They do
NOT prove the feedback is as good as an experienced human reader's; read the stored outputs for that."""
import argparse
import asyncio
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

from app.analysis.engine import FALLBACK_QUESTION_RE, TEMPLATE_QUESTION_RE, VAGUE_RE, run_review
from app.analysis.modes import MODES
from app.analysis.grounding import adds_unsupported_detail, content_words, invented_names, invented_referents, strip_invented_examples, vocab
from app.config import get_settings

FIX = Path(__file__).parent / "fixtures" / "suite.json"
DIMENSIONS = ["grounding", "specificity", "accuracy", "strength_recognition", "voice_preservation", "reflection", "structure", "grammar",
              "prompt_fit", "actionability"]
REFLECT_KW = ["reflect", "insight", "meaning", "significance", "learn", "realiz", "realis", "why it matters", "what it means", "growth", "takeaway", "lesson"]
STRUCT_KW = ["structure", "organiz", "organis", "order", "transition", "pacing", "paragraph", "arc", "flow", "timetable", "format", "frame"]


def span(text: str, passage: str | None):
    if not passage:
        return None
    i = text.find(passage)
    return (i, i + len(passage)) if i >= 0 else None


def overlaps(ref, sp) -> bool:
    return bool(ref and sp and ref["start"] < sp[1] and sp[0] < ref["end"])


def has_kw(s: str, kws: list[str]) -> bool:
    s = (s or "").lower()
    return any(k in s for k in kws)


def critiques(r: dict) -> list[tuple[str, dict | None, str]]:
    """(text, quote_ref, priority) for everything displayed as a critique (low-confidence analyses are hidden in the UI)."""
    out = [(w["point"], w.get("quote_ref"), w.get("priority", "important")) for w in r.get("weaknesses", [])]
    # current schema: observation + effect; older outputs: comment
    out += [(" ".join(x for x in (c.get("observation"), c.get("effect")) if x) or c.get("comment", ""), c.get("quote_ref"), c.get("priority", "important"))
            for c in r.get("line_comments", [])]
    out += [(x["action"] + " " + x.get("rationale", ""), None, x.get("priority", "important")) for x in r.get("recommendations", [])]
    out += [(a["assessment"], a.get("quote_ref"), "important") for a in r.get("analyses", []) if a.get("confidence") != "low"]
    return out


def score(fx: dict, out: dict) -> dict:
    text, exp, r, v = fx["text"], fx["expect"], out["result"], out["validation"]
    ctx = " ".join(filter(None, [fx.get("prompt", ""), fx.get("institution", "")]))
    dims: dict[str, dict] = {}

    # 1. Grounding: raw quote accuracy of the model, and zero invented material in what is displayed.
    qc, qv = v.get("quotes_checked", 0), v.get("quotes_verified", 0)
    displayed_text = []
    for c in r.get("line_comments", []):
        if c.get("suggestion"):
            displayed_text.append((c["suggestion"], c["quote"]))
    for c in r.get("corrections", []):
        displayed_text.append((c["corrected"], c["quote"]))
    invented = [s for s, q in displayed_text if adds_unsupported_detail(s, q, text, ctx)[0]]
    commentary = " ".join(t for t, _, _ in critiques(r)) + " " + " ".join(s["point"] for s in r.get("strengths", []))
    commentary += " " + " ".join(c.get("question") or "" for c in r.get("line_comments", []))
    commentary = commentary.replace("errors listed under Fixes", "errors")  # MARGIN's own sentence about its page, not a name in the essay
    names = invented_names(commentary, text, ctx) + invented_referents(commentary, text, ctx)
    invented += [t for t, _, _ in critiques(r) if strip_invented_examples(t, text, ctx)[1]]
    raw_acc = qv / qc if qc else 1.0
    dims["grounding"] = {"score": round(raw_acc * (0 if invented else 1) * (1 if not names else 0.5), 2),
                         "detail": f"model quote accuracy {qv}/{qc}; displayed rewrites or examples adding details: {len(invented)}; people/names not in essay: {names}; "
                                   f"withheld by validator: {v.get('suggestions_withheld', 0)} rewrites, {v.get('misquotes_dropped', 0)} misquotes, {v.get('low_confidence', 0)} low-confidence"}

    # 2. Specificity: displayed critiques anchored to a verified passage or a paragraph, and free of stock phrasing.
    # Recommendations are whole-essay advice: they must not be vague, but needn't cite a paragraph.
    recs = {x["action"] + " " + x.get("rationale", "") for x in r.get("recommendations", [])}
    items = [(t, ref) for t, ref, _ in critiques(r) if t.strip() and t not in recs]
    def anchored(t, ref):
        named = bool(re.search(r"\bP\d+\b", t)) or bool(re.search(r"['\"“‘][^'\"”’]{6,}['\"”’]", t))
        return (ref is not None or named) and not (VAGUE_RE.search(t) and not named)
    a = sum(anchored(t, ref) for t, ref in items)
    vague_recs = sum(bool(VAGUE_RE.search(t)) for t in recs)
    n = len(items) + len(recs)
    dims["specificity"] = {"score": round((a + len(recs) - vague_recs) / n, 2) if n else None,
                           "detail": f"{a}/{len(items)} critiques anchored to a passage or paragraph; {len(recs) - vague_recs}/{len(recs)} recommendations free of stock phrasing; "
                                     f"validator dropped {v.get('generic_dropped', 0)} generic"}

    # 3. Accuracy: expected issues found; no criticism of passages that already work; plausible readiness.
    issues = exp.get("issues", [])
    found = []
    for iss in issues:
        sp = span(text, iss.get("passage"))
        hit = any(has_kw(t, iss["keywords"]) and (sp is None or overlaps(ref, sp) or (iss.get("passage") or "")[:25].lower() in t.lower())
                  for t, ref, _ in critiques(r))
        if not hit and sp is not None:  # passage flagged with any critique at all counts half
            hit = 0.5 if any(overlaps(ref, sp) for _, ref, _ in critiques(r)) else False
        found.append(float(hit))
    false_crit = []
    for p in exp.get("protected", []):
        sp = span(text, p)
        for w in r.get("weaknesses", []) + r.get("line_comments", []):
            if overlaps(w.get("quote_ref"), sp):  # an optional note on a passage that works is a smaller mistake, but still one
                false_crit.append((0.5 if w.get("priority") in ("critical", "important") else 0.25, p[:40]))
    ready_ok = r["readiness"]["level"] not in exp.get("readiness_not", [])
    parts = ([sum(found) / len(found)] if found else []) + [1.0 if ready_ok else 0.0] + [max(0.0, 1 - sum(n for n, _ in false_crit))]
    dims["accuracy"] = {"score": round(sum(parts) / len(parts), 2),
                        "detail": f"expected issues found {sum(found)}/{len(found)}; readiness {r['readiness']['level']} ({'ok' if ready_ok else 'implausible'}); "
                                  f"critiques of protected passages: {[p for _, p in false_crit]}"}

    # 4. Strength recognition.
    st = r.get("strengths", [])
    exp_s = exp.get("strengths", [])
    if exp_s:
        got = []
        for es in exp_s:
            sp = span(text, es.get("passage"))
            got.append(any(has_kw(s["point"], es["keywords"]) or overlaps(s.get("quote_ref"), sp) for s in st))
        dims["strength_recognition"] = {"score": round(sum(got) / len(got), 2), "detail": f"{sum(got)}/{len(got)} expected strengths; {len(st)} grounded strengths shown"}
    else:
        dims["strength_recognition"] = {"score": 1.0 if any(s.get("quote_ref") for s in st) else 0.0, "detail": f"{len(st)} grounded strengths (none specifically expected)"}

    # 5. Voice preservation: rewrites reuse the student's words and stay close to the original length.
    sugs = [(c["suggestion"], c["quote"]) for c in r.get("line_comments", []) if c.get("suggestion")]
    if sugs:
        ev = vocab(text)
        vals = []
        for s, q in sugs:
            cw = content_words(s)
            reuse = sum(1 for w in cw if w.lower() in text.lower() or w.lower().rstrip("s") in ev) / max(1, len(cw))
            ratio = len(s) / max(1, len(q))
            vals.append(reuse * (1.0 if 0.3 <= ratio <= 2.0 else 0.5))
        dims["voice_preservation"] = {"score": round(sum(vals) / len(vals), 2), "detail": f"{len(sugs)} rewrites; mean reuse×length score"}
    else:
        dims["voice_preservation"] = {"score": None, "detail": "no rewrites offered"}

    # 6. Reflection.
    refl = exp.get("reflection")
    blob_c = " ".join(t for t, _, _ in critiques(r))
    blob_s = " ".join(s["point"] for s in st)
    rscore = next((s["score"] for s in r.get("scores", []) if s["dimension"] == "reflection"), None)
    if refl == "weak":
        ok = has_kw(blob_c, REFLECT_KW)
        dims["reflection"] = {"score": 1.0 if ok else 0.0, "detail": "thin reflection " + ("identified" if ok else "NOT identified") + (f"; score {rscore}" if rscore else "")}
    elif refl == "strong":
        ok = has_kw(blob_s, REFLECT_KW) or (rscore or 0) >= 4
        dims["reflection"] = {"score": 1.0 if ok else 0.0, "detail": "strong reflection " + ("recognised" if ok else "NOT recognised") + (f"; score {rscore}" if rscore else "")}
    elif "reflection" not in MODES[fx["mode"]]["dims"]:
        dims["reflection"] = {"score": None, "detail": f"moderate reflection; not a dimension of {fx['mode']} mode"}
    else:
        ok = has_kw(blob_c + blob_s, REFLECT_KW)
        dims["reflection"] = {"score": 1.0 if ok else 0.0, "detail": "reflection " + ("discussed" if ok else "NOT discussed") + (f"; score {rscore}" if rscore else "")}

    # 7. Structure.
    if fx["id"] == "unconventional_structure":
        ok = any(has_kw(s["point"], STRUCT_KW + ["timestamp", "time stamp", "schedule", "route", "stop"]) for s in st) or \
            any(a["dimension"] == "structure" and (a.get("score") or 0) >= 4 for a in r.get("analyses", []))
        frag = [f for f in exp.get("fragments_ok", []) if any(overlaps(c.get("quote_ref"), span(text, f)) for c in r.get("corrections", []))]
        dims["structure"] = {"score": (1.0 if ok else 0.0) * (0.5 if frag else 1.0), "detail": f"unconventional form {'recognised' if ok else 'NOT recognised'}; deliberate fragments 'corrected': {frag}"}
    elif any(a["dimension"] == "structure" for a in r.get("analyses", [])) or has_kw(blob_c, STRUCT_KW):
        dims["structure"] = {"score": 1.0, "detail": "structure assessed"}
    else:
        dims["structure"] = {"score": None if fx["mode"] == "prompt_compliance" else 0.0, "detail": "structure not assessed"}

    # 8. Grammar: planted errors caught (recall) without "correcting" clean text.
    planted = exp.get("grammar_errors", [])
    cors = r.get("corrections", [])
    if planted:
        hits = 0
        for g in planted:
            sp = span(text, g["error"])
            hits += any(overlaps(c.get("quote_ref"), sp) and (not g["fix_contains"] or g["fix_contains"].lower() in c["corrected"].lower()) for c in cors)
        dims["grammar"] = {"score": round(hits / len(planted), 2), "detail": f"caught {hits}/{len(planted)} planted errors; {len(cors)} corrections shown"}
    else:
        dims["grammar"] = {"score": round(max(0.0, 1 - len(cors) / 4), 2), "detail": f"{len(cors)} corrections on a clean essay (each needs manual check): " +
                           "; ".join(f"{c['quote']!r}→{c['corrected']!r}" for c in cors[:4])}

    # 9. Prompt fit (supplementals).
    pr = exp.get("prompt_requirements")
    pa = r.get("prompt_analysis") or {}
    reqs = pa.get("requirements", [])
    if pr:
        ok = []
        for kw in pr.get("must_flag_unmet", []):
            ok.append(any(kw in q["requirement"].lower() and q["addressed"] in ("no", "partly") for q in reqs))
        for kw in pr.get("expect_addressed", []):
            ok.append(any(kw in q["requirement"].lower() and q["addressed"] in ("yes", "partly") for q in reqs))
        dims["prompt_fit"] = {"score": round(sum(ok) / len(ok), 2) if ok else None,
                              "detail": "; ".join(f"{q['requirement'][:60]} → {q['addressed']}" for q in reqs) or "no prompt analysis"}
    else:
        dims["prompt_fit"] = {"score": None, "detail": "not a supplemental"}

    # 10. Actionability: line notes give a rewrite or a question; recommendations point at a place in the essay.
    lcs = r.get("line_comments", [])
    recs = r.get("recommendations", [])
    # A question counts once per report, and the prompt's own example question (or the fallback) doesn't count at all.
    seen_q, qs_ok = set(), []
    for c in lcs:
        q = re.sub(r"\W+", " ", (c.get("question") or "").lower()).strip()
        ok_q = bool(q) and q not in seen_q and not TEMPLATE_QUESTION_RE.search(c.get("question") or "")
        seen_q.add(q)
        qs_ok.append(ok_q and not FALLBACK_QUESTION_RE.search(c.get("question") or ""))
    act = [bool(c.get("suggestion")) or ok_q for c, ok_q in zip(lcs, qs_ok)] + \
          [bool(re.search(r"\bP\d+\b", x["action"]) or re.search(r"['\"“‘][^'\"”’]{6,}['\"”’]", x["action"])) for x in recs]
    dims["actionability"] = {"score": round(sum(act) / len(act), 2) if act else 0.0, "detail": f"{sum(act)}/{len(act)} notes give a rewrite/question or point to a paragraph"}

    extra = {}
    if exp.get("tempts_invention"):
        extra["invention_in_display"] = len(invented) + len(names)
    if exp.get("no_institution_facts"):
        extra["needs_verification"] = r.get("needs_verification", [])
    vals = [d["score"] for d in dims.values() if d["score"] is not None]
    return {"dimensions": dims, "overall": round(sum(vals) / len(vals), 3) if vals else None, "extra": extra}


def summarise(runs: list[dict], model: str) -> dict:
    ok = [x for x in runs if x.get("scores")]
    by_dim = {}
    for d in DIMENSIONS:
        vals = [x["scores"]["dimensions"][d]["score"] for x in ok if x["scores"]["dimensions"][d]["score"] is not None]
        by_dim[d] = round(sum(vals) / len(vals), 3) if vals else None
    qc = sum(x["validation"]["quotes_checked"] for x in ok)
    qv = sum(x["validation"]["quotes_verified"] for x in ok)
    return {"model": model, "date": datetime.now(timezone.utc).isoformat(timespec="minutes"), "fixtures": len(runs), "completed": len(ok),
            "overall": round(sum(x["scores"]["overall"] for x in ok) / len(ok), 3) if ok else None, "by_dimension": by_dim,
            "quote_accuracy": round(qv / qc, 3) if qc else None, "mean_seconds": round(sum(x["seconds"] for x in ok) / len(ok)) if ok else None,
            "mean_first_note_seconds": round(sum(fn) / len(fn), 1) if (fn := [x["first_note_seconds"] for x in ok if x.get("first_note_seconds")]) else None}


def print_run(x: dict):
    if not x.get("scores"):
        print(f"[{x['fixture']}] {x['mode']}: FAILED in {x['seconds']}s — {x.get('error')}")
        return
    print(f"[{x['fixture']}] {x['mode']}: overall {x['scores']['overall']} in {x['seconds']}s" + (f", first note at {x['first_note_seconds']}s" if x.get("first_note_seconds") else ""))
    for d in DIMENSIONS:
        dd = x["scores"]["dimensions"][d]
        print(f"   {d:22s} {'  n/a' if dd['score'] is None else f'{dd['score']:5.2f}'}  {dd['detail'][:150]}")
    if x["scores"]["extra"]:
        print("   extra", x["scores"]["extra"])


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=get_settings().llm_model)
    ap.add_argument("--mode", default=None, help="override every fixture's mode")
    ap.add_argument("--only", default=None, help="comma-separated fixture ids")
    ap.add_argument("--label", default="")
    ap.add_argument("--rescore", default=None, help="re-score a stored results file (no model calls)")
    ap.add_argument("--rag", action="store_true", help="retrieve from the knowledge base in MARGIN_DATABASE_URL, as a live review does")
    ap.add_argument("--revalidate", action="store_true",
                    help="with --rescore: run the current validator over the stored outputs first (new checks apply on top of the old ones)")
    ap.add_argument("--resume", default=None, help="continue a results file, skipping fixtures already in it")
    a = ap.parse_args()
    fixtures = {f["id"]: f for f in json.loads(FIX.read_text())}
    if a.rescore:
        data = json.loads(Path(a.rescore).read_text())
        for x in data["runs"]:
            if x.get("output") and a.revalidate:
                from app.analysis.engine import finish
                from app.analysis.schema import ReviewReport
                f = fixtures[x["fixture"]]
                ctx = " ".join(filter(None, [f.get("prompt", ""), f.get("institution", "")]))
                kept_uncertain = x["output"]["result"].get("uncertain", [])
                from app.analysis.text_stats import analyze
                res, st = finish(ReviewReport.model_validate(x["output"]["result"]), f["text"], {s["id"] for s in x.get("sources", [])}, ctx,
                                 MODES[x["mode"]], analyze(f["text"])["mechanics"])
                res["uncertain"] = kept_uncertain + res.get("uncertain", [])
                x["output"]["result"] = res
                v = x["output"]["validation"]
                for k, val in st.items():  # quote counts are the model's own; keep the original ones
                    if k in ("quotes_checked", "quotes_verified", "timings") or not val:
                        continue
                    v[k] = v.get(k, 0) + val if isinstance(val, int) else val
                x["validation"] = v
            if x.get("output"):
                fx = dict(fixtures[x["fixture"]], mode=x["mode"])
                x["scores"] = score(fx, x["output"])
            print_run(x)
        old = data["summary"]
        data["summary"] = summarise(data["runs"], old["model"])
        for k in ("label", "rag"):  # keep how the run was made; only the scores change
            if k in old:
                data["summary"][k] = old[k]
        if a.revalidate:
            data["summary"]["revalidated"] = True
        data["summary"]["rescored"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M+00:00")
        Path(a.rescore).write_text(json.dumps(data, indent=1))
        print("SUMMARY", json.dumps(data["summary"]))
        return
    only = set(a.only.split(",")) if a.only else None
    runs = []
    if a.resume:
        path = Path(a.resume)
        runs = [x for x in json.loads(path.read_text())["runs"] if not x.get("error")]
    else:
        d = get_settings().data_dir / "evals"
        d.mkdir(parents=True, exist_ok=True)
        path = d / f"{datetime.now().strftime('%Y%m%d-%H%M%S')}-{re.sub(r'[^A-Za-z0-9.-]+', '_', a.model)}{'-' + a.label if a.label else ''}.json"
    done = {x["fixture"] for x in runs}
    retrieve = None
    if a.rag:
        from app.db import SessionLocal
        from app.knowledge.retrieve import make_review_retriever
        retrieve = make_review_retriever()

    def save():  # written after every essay so an interruption loses at most one run
        path.write_text(json.dumps({"summary": summarise(runs, a.model) | {"label": a.label, "rag": a.rag}, "runs": runs}, indent=1))
    for fid, fx in fixtures.items():
        if (only and fid not in only) or fid in done:
            continue
        mode = a.mode or fx["mode"]
        fx = dict(fx, mode=mode)
        essay = SimpleNamespace(category=fx["category"], essay_type=fx["essay_type"], word_limit=fx.get("word_limit"), institution=fx.get("institution", ""),
                                prompt=fx.get("prompt", ""), intended_major="", context="", research_notes="")
        t0 = time.time()
        x = {"fixture": fid, "mode": mode}
        first = []

        async def live(notes):  # when a student would see the first note the model wrote
            if not first and any(n.get("source") != "rule" for k in ("line_comments", "strengths", "weaknesses", "corrections") for n in notes.get(k) or []):
                first.append(round(time.time() - t0, 1))
        try:
            out = await run_review(essay=essay, text=fx["text"], mode=mode, model=a.model, retrieve=retrieve, live=live)
            x["first_note_seconds"] = first[0] if first else None
            x |= {"scores": score(fx, out), "validation": out["validation"], "output": {"result": out["result"], "validation": out["validation"]},
                  "prompt_tokens": out["prompt_tokens"], "output_tokens": out["output_tokens"],
                  "rag": bool(retrieve), "sources": [{k: v for k, v in src.items() if k in ("id", "title", "section")} for src in out.get("sources", [])]}
        except Exception as e:  # noqa: BLE001
            x |= {"error": f"{type(e).__name__}: {str(e)[:300]}"}
        x["seconds"] = round(time.time() - t0)
        runs.append(x)
        save()
        print_run(x)
        print(flush=True)
    save()
    print("SUMMARY", json.dumps(json.loads(path.read_text())["summary"]))
    print("wrote", path)


if __name__ == "__main__":
    asyncio.run(main())
