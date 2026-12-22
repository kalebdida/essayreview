# Review-quality evaluation results

> The runs of December 22 with the new default model are summarised in [MODEL_COMPARISON.md](../MODEL_COMPARISON.md). This page covers the runs of December 21.

Recorded 2026-12-21 on the test container (Xeon 2.3 GHz, 4 vCPU, no GPU). The essays are fictional and written for this suite (`backend/eval/fixtures/suite.json`). No student essays are used anywhere in evaluation. The essays run from 100 to 518 words, so they are shorter on average than a real 650-word personal statement, and real reviews will take longer than the times here.

## How to read these numbers

Each score is a transparent heuristic over the validated report. The checks are keyword and passage-overlap tests against expectations written for each essay, for example "must flag the missing Hollis resource", "must not criticise this passage", or "these 9 grammar errors are planted". The heuristics catch regressions: fabricated quotes, invented details in rewrites, invented people, missed obvious problems, criticism of passages that work, and generic comments. **They do not measure whether feedback is as good as an experienced reader's.** I also read the stored outputs by hand, and what I found is summarised below. One run per essay means a single essay's score moves by ±0.1 between runs through model randomness alone, so compare the aggregates, not individual cells.

The ten dimensions:

| Dimension | What is checked |
|---|---|
| grounding | Quotes the model claims are verbatim really are. No displayed rewrite, example or question adds people, events or details the essay doesn't contain. |
| specificity | Critiques point to a paragraph or exact passage. Recommendations avoid stock phrasing. |
| accuracy | Each essay's known problems are found. Readiness is sensible. Strong passages are not criticised. |
| strength_recognition | Each essay's known strengths are named, with a grounded quote. |
| voice_preservation | Rewrites reuse the student's words rather than replacing their voice. |
| reflection | Thin reflection is identified, and strong reflection is recognised. |
| structure | Structure is assessed. The unconventional (timetable) essay's form is recognised and its deliberate fragments are not "corrected". |
| grammar | Planted errors are caught, and clean essays get no corrections. |
| prompt_fit | Supplementals: unmet prompt requirements are flagged, and no facts about the institution are invented. |
| actionability | Notes give a rewrite, a question or a paragraph to act on. |

Reproduce with:

```bash
cd backend
python -m eval.run_eval --model qwen3:4b --label mine          # ~55 min for all 8 essays on this hardware
python -m eval.report data/evals/<file>.json docs/evals/qwen3_4b-v3.json
python -m eval.run_eval --rescore <file>.json                  # re-score stored outputs with the current scorer, no model
```

## Engine versions on qwen3:4b (comprehensive and prompt-compliance modes)

- **baseline-oldcode** is the engine as it was before this phase (commit `9bd3774`), run through the same suite.
- **v2** adds evidence-first validation, fewer and sharper notes, observation/effect/question separation and confidence levels.
- **v3** is the current engine. On top of v2, it removes invented people and places, removes made-up examples from advice, catches common mechanics errors deterministically, and anchors analyses to verbatim phrases.

All three files were rescored with the same, current scorer. The validator kept improving after the v3 run, so the last column replays the stored v3 outputs through the validator as it stands now (`--revalidate`). That adds template-question removal, verdict checks, requirement consistency and rule-based mechanics fixes. The model's words are unchanged; only what the validator lets through differs.

| | baseline (old engine) | v2 | v3 | v3, current validator |
|---|---|---|---|---|
| Essays completed | 8/8 | 8/8 | 8/8 | 8/8 |
| **Overall score** | 0.74 | 0.82 | 0.83 | **0.84** |
| Model quote accuracy | 97% | 100% | 100% | 100% |
| **Mean seconds per review** | 578 | 405 | 395 | **395** |
| Mean output tokens | 2,178 | 1,409 | 1,388 | 1,388 |
| **grounding** | **0.19** | 0.81 | 1.00 | **1.00** |
| specificity | 0.68 | 0.52 | 0.62 | 0.62 |
| accuracy | 0.94 | 0.91 | 0.94 | 0.94 |
| strength recognition | 0.85 | 0.94 | 0.77 | 0.77 |
| voice preservation | 0.58 | 0.82 | 0.81 | 0.81 |
| reflection | 0.71 | 0.86 | 0.86 | 0.86 |
| structure | 1.00 | 1.00 | 0.83 | 0.83 |
| grammar | 0.76 | 0.73 | 0.79 | 0.82 |
| prompt fit | 1.00 | 1.00 | 1.00 | 1.00 |
| actionability | 0.93 | 0.79 | 0.85 | 0.85 |

Per essay (overall / seconds):

| Essay | baseline | v2 | v3 |
|---|---|---|---|
| strong_ps | 0.64 / 708 s | 0.85 / 625 s* | 0.93 / 461 s |
| generic_ps | 0.74 / 487 s | 0.90 / 360 s | 0.94 / 373 s |
| polished_shallow | 0.96 / 618 s | 0.84 / 380 s | 0.93 / 440 s |
| grammar_weak_ideas | 0.69 / 775 s | 0.81 / 407 s | 0.83 / 430 s |
| unconventional_structure | 0.64 / 682 s | 0.67 / 463 s | 0.60 / 506 s |
| supp_partial | 0.83 / 346 s | 0.88 / 305 s | 0.75 / 334 s |
| supp_strong | 0.68 / 493 s | 0.83 / 415 s | 0.81 / 385 s |
| ambiguous_sparse | 0.74 / 513 s | 0.83 / 287 s | 0.88 / 232 s |

\* This run competed for CPU with another process.

### What changed, in plain terms

- **Fabrication.** The old engine showed students invented material in 7 of 8 reviews. Examples include rewrites that added events, a "Design Lab" at a fictional university, and a name ("Trim") that is not in the essay. v2 cut that to 2 of 8: a question about a "patient" the essay never mentions, copied from an example in the prompt, and a recommendation with a made-up "e.g." event. **v3 showed none.** The validator removed what the model still produced: 2 rewrites withheld, 3 questions dropped, 4 corrections rejected, and 2 analyses marked low-confidence and hidden.
- **Speed.** Mean review time fell 32%, from 578 s to 395 s, mostly because the model now writes 36% fewer tokens. The content students act on was not cut; see [PERFORMANCE.md](../PERFORMANCE.md).
- **Specificity fell from the baseline** (0.68 → 0.62). The old engine wrote more notes and quoted more often, which counts as "anchored" even when the quote was decorative. The newer engines write fewer critiques, and several are about absences ("does not name a resource at Hollis") that have nothing to quote. I treat this as a scorer limitation, not a regression, but have kept the number as measured.
- **Strength recognition dropped in v3** (0.94 → 0.77). On supp_partial, v3 praised the toaster hook rather than the drivetrain detail the fixture expects. On strong_ps and unconventional_structure, it named 2 of the 3 expected strengths. This is within run-to-run variation for single runs, but I have not shown that it is noise.

## What a manual read of the v3 outputs found

I read every displayed rewrite, question and recommendation in the v3 run.

- **No invented people, places, events or institutional facts** reached a student. The supplemental reviews flag the missing Hollis resource and do not invent one. The one recommendation that proposed an example program ("Hollis's Advanced…") was moved to "uncertain" by the validator.
- **One proposed sentence contradicts the essay.** strong_ps suggests adding "the earring was never lost, but it was waiting to be found", but the essay says the woman "had probably lost it years ago". It uses the essay's own words, so lexical checks pass it. Detecting contradictions needs semantic checking that the engine doesn't do. **This is a known residual risk.** Proposed wording is always shown as optional and is never applied automatically.
- **One "correction" was a style rewrite** that added an example from elsewhere in the essay, justified as "too vague". The validator now rejects this (`test_correction_that_rewrites_with_words_from_elsewhere_is_not_minimal`). Every other correction stored across all runs still passes.
- **One analysis referred to a "classroom"** the scorer treated as invented, but the essay says "listen in class". That was a false positive, fixed with referent aliases. The same check found that a low-confidence analysis was being shown verbatim as a score's explanation. That has been fixed too: the explanation is now hidden and the number is marked unexplained.
- **Weak but not fabricated:** a few rewrites are clumsy ("Step demanded attention. Breath felt earned.") or blur the student's meaning (supp_strong's definition of community). These count against voice preservation and are model limits at this size.
- **Missed problems:** on unconventional_structure the model read the timetable form as "a clear temporal sequence" and scored structure 3/5 without recognising it as deliberate. On grammar_weak_ideas a comprehensive review caught only 3 of 9 planted errors. Grammar mode does better; see below.

## Files

| File | Contents |
|---|---|
| `qwen3_4b-baseline-oldcode.json` | Old engine, 8 essays |
| `qwen3_4b-v2.json` | v2 engine, 8 essays |
| `qwen3_4b-v3.json` | Current engine, 8 essays |
| `qwen3_4b-v3-revalidated.json` | The same outputs through the current validator |
| `qwen3_1.7b-v3.json`, `qwen3_1.7b-v3-revalidated.json` | Small model, 8 essays (see [MODEL_COMPARISON.md](../MODEL_COMPARISON.md)) |
| `*-grammar-v3*.json` | Grammar mode, 3 essays |

Each file has, per essay: the scores with a human-readable reason for every dimension, the validator's statistics, the full validated output, token counts and time.
