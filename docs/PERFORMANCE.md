# Review performance

> **Update, 2026-12-22.** With the new default model (gemma4:e4b-it-qat) and a shorter report, a full review takes **about 2 minutes** on the test container without a library and 2 min 40 s with the full one, and the first note appears after half a minute instead of at the end. In the app, reading ahead while the student is still in the editor brings that first note down to about 6 seconds. See [MODEL_COMPARISON.md](MODEL_COMPARISON.md). What follows below is the earlier work on qwen3:4b.

## Hosted, December 22

Measured on the live site: Render's free plan (0.15 of a processor, 512 MB), Supabase, and Gemma 4 26B at Cloudflare. The essays are the fictional ones of the eval suite.

| Version | Reviews | Whole review | First checked note |
|---|---|---|---|
| One answer | 8 | 8.6 to 21.7 s, mean 16.8 | 2.9 to 5.6 s |
| Two halves at once | 5 | 11.1 to 16.2 s | 3.2 to 4.9 s |
| Five parts at once | 9 | 8.9 to 13.1 s; two took 21.8 and 30.8 (below) | 2.6 to 4.8 s |
| The same, with a second copy asked when one stays silent, **three students at once** | 6 | **8.6 to 12.0 s, mean 10.4** | 3.4 to 4.4 s |

**Where the time went, and what was done**
1. **Writing.** Each part comes at 41 to 48 tokens a second, however many are written at once. A review is about 1,000 tokens, so one answer needs over 16 seconds and five parts need as long as the longest of them, 5 to 9 seconds.
2. **A silent copy of the model.** In two reviews one or two parts waited 20 seconds for their first word while the others took one. Now another copy is asked after 2.5 seconds. With one in three requests made to hang for 20 seconds, three reviews took 9.6 to 14.0 s instead of up to 29.7.
3. **The small server.** A review used about one second of processor time, which is 6 to 7 seconds of waiting on 0.15 of a processor. Now 0.43 s. What cost most was comparing words for the checks (done once per word now), writing progress to the database (kept in memory now), and handling every token on its own (read in batches now).
4. **The library.** Looking up passages and lessons takes 0.1 to 0.4 s (was 0.5 to 1.6), and only the two parts that use them wait for it.

Item 2's test and the processor times come from a local copy of the server held to 0.15 of a processor, with a stand-in for Cloudflare.

## In the browser, December 22

Measured in Chromium on a 4-processor machine without a graphics chip, where the processor draws everything. That is harder than on nearly every phone or laptop.

| | Before | After |
|---|---|---|
| Essay page with the moving ink in 3D | 20 pictures a second | 53 |
| Dashboard, the same | 37 | 47 |
| Flat pictures, front page, nobody touching anything | 78% of a processor | 9% |
| Flat pictures, essay page while a review runs | over 100% | about 40% |
| Any page at rest with flat pictures | 0 to 5% | the same |

What made the difference: no blurred glass (`backdrop-filter`) in front of anything that moves, no blurred shadow (`filter: drop-shadow`) on anything that moves, and the drifting page of the flat scenes moves in small steps. Side by side the look is the same.

## On your own machine, December 21

Recorded 2026-12-21. Every number here was measured, and the raw data is in `docs/perf/` (timings and token counts only, no essay text). Run it again with:

```bash
cd backend
python -m eval.profile_review --model qwen3:4b --fixtures strong_ps --label mylabel   # per-stage timings
python -m eval.bench_decoding --model qwen3:4b                                       # decoding speed by output format
```

## Hardware

| | Test container | Reference laptop (target) |
|---|---|---|
| CPU | Intel Xeon @ 2.30 GHz, 4 vCPU visible | Intel i7-1255U (2P + 8E cores) |
| RAM | 16.5 GB | 16 GB |
| GPU | none (CPU inference) | Iris Xe (not used by Ollama on Linux by default) |

I don't have the reference laptop, so every figure comes from the container. The i7-1255U has more cores and higher boost clocks, so it should be no slower, but that has not been measured.

## Where the time goes (profiled before any optimisation)

The code at commit `9bd3774` was instrumented without changing behaviour. A comprehensive review was run on qwen3:4b with `num_ctx` 8192 and thinking off.

| Stage | strong_specific (260 words), cold | strong_specific, warm | strong_ps (518 words), warm |
|---|---|---|---|
| Model load | 64.2 s | 0 s | 0 s |
| Text statistics | 4 ms | <10 ms | <10 ms |
| Retrieval (embed + hybrid search) | 10.6 s (embedding model cold) | 0.8 s | 0.4 s |
| Prompt build | <1 ms | <1 ms | <1 ms |
| Prompt evaluation | 1,955 tok / 26.1 s | 1,949 tok / 7.3 s | 2,259 tok / 18.8 s |
| **Generation** | **2,423 tok / 732.8 s** | **2,584 tok / 739.0 s** | **2,434 tok / 655.9 s** |
| Validation | 5 ms | 1 ms | <1 ms |
| **End to end** | **833.8 s (13.9 min)** | **747.5 s (12.5 min)** | **675.5 s (11.3 min)** |

Database writes measured separately were in the tens of milliseconds. There was one model call per review, with no retries in these runs.

**Conclusion.** In a warm review, **97% of the time is the model writing output tokens**, at about 3.3–3.7 tokens/s. Prompt evaluation is 1–3%, retrieval under 1%, and everything else is noise. The only levers that matter are (a) how many tokens the model writes and (b) how fast it writes them.

### Decoding speed by output format (400 tokens, same prompt)

| Model | JSON schema (what we use) | Plain JSON mode | No format |
|---|---|---|---|
| qwen3:4b | 3.98 tok/s | 4.23 tok/s | 4.20 tok/s |
| qwen3:1.7b | 8.86 tok/s | 8.27 tok/s | 7.09 tok/s |

Schema-constrained decoding costs about 5% on qwen3:4b and nothing measurable on qwen3:1.7b. Dropping it would save little and lose the structure guarantee, so it stays. In long runs, speed per token falls as the context grows (3.3–3.7 tok/s across 2,000+ output tokens).

### Why a local review is one answer
A multi-call pipeline (e.g. outline first, then comments, then a rewrite pass) re-sends the essay and instructions for every stage. Each stage would pay prompt evaluation again (7–27 s) and write its own JSON wrapper, and none of them removes output the student needs. The non-model stages (statistics, retrieval, grounding validation) already run outside the model and take under 1 s together. Profiling therefore did not justify a staged design on a machine that writes one thing at a time. A hosted model is different: see [ARCHITECTURE.md](ARCHITECTURE.md#one-answer-or-five-parts-at-once).

## What changed

1. **Fewer, better output tokens.** Before, the model wrote a 2–3 sentence analysis for each of 10 dimensions, a separate scores object repeating them, and filler notes. Now each analysis is one sentence that names a paragraph, the score sits inside the analysis (no duplicate scores object), the note count ranges were tightened (comprehensive: 3–6 line comments), and the prompt asks for fewer, sharper notes. This cut written analysis text from 4,962 to 2,420 characters on strong_ps. The student-facing content was not cut. Line comments now separate observation, effect and question, which is *more* text per note (3,887 characters).
2. **Model kept warm.** `keep_alive` (default 30 min, `MARGIN_LLM_KEEP_ALIVE`) is sent on every chat and embedding call. Without it, Ollama unloads after 5 minutes and the next review pays a ~64 s load plus a ~10 s embedding-model load.
3. **Context sized to the job.** `num_ctx` is raised automatically only when a long essay plus research notes would not fit (estimated prompt + output > 8,192 tokens). This avoids silent truncation without paying for a large context on every review.
4. **Truncation retry.** If the model hits the output limit, the retry asks it to be brief, instead of failing on cut-off JSON.
5. **Visible progress.** The token stream is counted against the expected output size for the mode, and the UI shows "Writing the report, roughly N%, about X min left" instead of a blank spinner.

## Baseline vs optimised (same essay, same model, warm)

| | Before (`9bd3774`) | After | Change |
|---|---|---|---|
| strong_ps, comprehensive, qwen3:4b | 675.5 s, 2,434 output tokens | 570.9 s, 1,818 output tokens | **−15% time, −25% tokens** |

The time fell by less than the tokens because decoding in this run was slower per token (3.35 vs 3.71 tok/s). The prompt is about 290 tokens longer because of the new grounding rules, and per-run variance on a shared vCPU is several percent.

### Across the whole eval suite (8 essays, 100–518 words, qwen3:4b)

The same eight fictional essays were run through the old engine and the current one. The old engine's file is `docs/evals/qwen3_4b-baseline-oldcode.json`; the current one's is `qwen3_4b-v3.json`.

| | Old engine (`9bd3774`) | Current engine | Change |
|---|---|---|---|
| Mean time per review | 578 s (9.6 min) | 395 s (6.6 min) | **−32%** |
| Median time per review | 566 s | 408 s | −28% |
| Fastest / slowest essay | 346 s / 775 s | 232 s / 506 s | |
| Mean output tokens | 2,178 | 1,388 | −36% |
| Mean prompt tokens | 1,752 | 2,098 | +20% (grounding rules) |
| Decoding speed | 3.77 tok/s | 3.51 tok/s | |
| Overall quality score | 0.74 | 0.83 | +0.09 |
| Grounding (no invented material shown) | 0.19 | 1.00 | |

Quality went up while time went down. Full results and a manual read of the outputs are in [evals/](evals/README.md).

## Honest assessment

- A comprehensive review on qwen3:4b took **4–8.5 minutes** across the suite (mean 6.6 min). The suite's essays are shorter than most real personal statements (100–518 words). The longest, strong_ps at 518 words, took 7.7 min, so **expect roughly 8–9 minutes for a full 650-word essay** on this hardware. That is faster than before, but still not fast.
- Going meaningfully faster on CPU requires a smaller model. qwen3:1.7b decodes about 2× faster and finished reviews 1.9× faster across the suite (208 s vs 395 s), but its feedback was generic and sometimes wrong (see [MODEL_COMPARISON.md](MODEL_COMPARISON.md)). Analysis quality was not traded for speed, so qwen3:4b stayed the default (until December 22).
- Focused modes (grammar, proofread, a single dimension) write far fewer tokens and finish in a fraction of the time.
- A GPU, or a machine with more fast cores, is the real speed fix. Nothing in the code assumes CPU.
