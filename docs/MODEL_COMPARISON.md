# Model comparison

## December 23: hosted, a review in five parts

The same eight fictional essays through the live site, with the whole library, one run. The answer key was corrected first, and the older results were scored again with it, so the columns compare like with like.

| | Five parts, 23 December | One answer, 22 December | gemma4:e4b-it-qat, local |
|---|---|---|---|
| Mean time per review | **9 s** (6.5 to 13 s) | 17 s | 128 s |
| First note on screen | **2.4 s** | 4.0 s | 28 s |
| **Overall score** | **0.95** | 0.91 | 0.85 |
| grounding, quotes copied exactly | 1.00, 1.00 | 1.00, 1.00 | 1.00, 1.00 |
| specificity | **0.96** | 0.72 | 0.48 |
| accuracy | 0.99 | 0.97 | 0.96 |
| strength recognition | 0.83 | 0.94 | 0.85 |
| reflection | 0.86 | 0.86 | 0.86 |
| structure | 1.00 | 0.88 | 1.00 |
| grammar | 1.00 | 0.96 | 0.95 |
| prompt fit | 1.00 | 1.00 | 1.00 |
| actionability | 0.97 | 0.96 | 0.73 |

**What was wrong with the key.** It listed "Now I know its choreography" as an error, but "its" is right there. The word "Fixes", from a sentence that MARGIN itself adds, counted as an invented name. And an optional note on a passage that works cost nothing; now it costs half as much as an important one. With the old key the five parts scored 0.93.

**What the score doesn't show.** Read by eye, weak drafts got specific, useful reviews. Strong ones were asked for things they already say: "How do you feel when she corrects your tones?" about an essay that goes on "I have stopped minding", or the advice to replace the best thought of the essay. The part that writes the main advice had to name at least one problem, so it found one. Since version `efa0346` it may find none, and a question goes when the essay answers it. The three strong essays then got 6 notes instead of 9, and the one that needs nothing is called ready. The two weak drafts that were run again kept all their main points. On these five essays the score is 0.92, before 0.93: one run each, too little to call it better or worse.

Two rules came after that, without the model: an optional complaint about a passage that the same report praises goes, and what a note itself calls slight is optional when the draft is nearly done. Applied to the 46 reviews stored so far they change 9, 7 of them of strong essays; no weak draft loses a main point. What is left: a strong essay is still asked now and then for something it says.

**Tried and left out: a second look by the model at its own notes.** The finished notes went back to the same model with two questions: does the essay already say this, and would the advice take away something good? One run on December 23 with 31 notes from 11 stored reviews. It caught 2 of the 5 notes known to be wrong, and it kept the only one that stands on a passage the answer key protects ("How do you feel when she corrects your tones?"). It flagged 6 more notes, 5 of them on strong essays; the key says nothing about those, so whether it was right is open. It would add 1 to 9 seconds to a review.

## December 22: hosted, Gemma 4 26B at Cloudflare

The same eight fictional essays and the same scorer as below: hosted through the live site with the whole library, local on the test container without one.

| | Gemma 4 26B, hosted | gemma4:e4b-it-qat, best local model |
|---|---|---|
| Essays | 8 | 8 |
| Mean time per review | **16.8 s** (about 10 s since reviews are written in five parts) | 128 s |
| First note on screen | 4.0 s | 28 s |
| **Overall score** | **0.90** | 0.83 |
| grounding, quotes copied exactly | 1.00, 1.00 | 1.00, 1.00 |
| **specificity** | **0.72** | 0.49 |
| accuracy | 0.99 | 0.96 |
| strength recognition | 0.94 | 0.85 |
| reflection | 0.86 | 0.86 |
| structure | 0.88 | 1.00 |
| grammar | 0.83 | 0.82 |
| prompt fit | 1.00 | 1.00 |
| **actionability** | **0.96** | 0.73 |

The score is of the version that writes a review in one answer, with the key as it was then. Reading the first reviews in five parts led to these changes: the parts no longer contradict each other, spelling no longer takes the place of the main advice, and every error that the rules find is listed.

## December 22: a new default, gemma4:e4b-it-qat

The same machine, essays and scorer as below, with the engine as it was on that day (fewer ratings, at most four problems and four line notes, problems written first).

| | gemma4:e4b-it-qat | gemma4:e4b-it-qat with the library | gemma4:e2b-it-qat | lfm2.5:8b | qwen3:4b (old default, old engine) |
|---|---|---|---|---|---|
| Essays | 8 | 4 | 5 | 2 | 8 |
| Mean time per review | **128 s** | 161 s | 96 s | 124 s | 395 s |
| First note on screen | 28 s | 37 s | 12 s | 46 s | at the end |
| Overall score | **0.83** | 0.86 | 0.81 | 0.82 | 0.83 |
| Quotes copied exactly | 1.00 | 1.00 | 0.94 | 1.00 | |

The essay sets differ, so only the first and last columns compare like with like; the qwen3 figure also used a longer report, so part of the gain is the engine. With the library, the four essays scored 1.00 for grounding and 0.94 for accuracy, but 0.57 for specificity, which is still the weakest point. granite4:7b-a1b-h was tried as well and dropped early.

Files: `evals/gemma4_e4b-v7.json`, `gemma4_e4b-v9-with-library-subset.json`, `gemma4_e2b-v6-subset.json`, `lfm2.5_8b-v7-subset.json`. A last run on the final prompts (`gemma4_e4b-v10-with-library-subset.json`, 2 essays) scored 0.86 in 156 s.

## December 21: qwen3, phi4-mini, granite3.3

Recorded 2026-12-21 on the test container (Xeon 2.3 GHz, 4 vCPU, 16.5 GB RAM, no GPU), all through Ollama with Q4_K_M weights, schema-constrained JSON and thinking off. Every model here has a licence that permits this use. Each licence was checked in the licence text bundled with the model, not only on a web page.

| Model | Parameters | Licence | RAM in use (approx.) |
|---|---|---|---|
| qwen3:4b (default at the time) | 4.0B | Apache-2.0 | 3.5 GB |
| qwen3:1.7b | 1.7B | Apache-2.0 | 2.0 GB |
| phi4-mini | 3.8B | MIT | 3.5 GB |
| granite3.3:2b | 2.5B | Apache-2.0 | 2.0 GB |

Method: the same fictional essays and the same engine and validator. Scores come from the eval heuristics described in [evals/README.md](evals/README.md), and I read every output by hand. **The heuristics alone flatter small models** (see below), so the manual reading carries as much weight as the numbers.

## qwen3:4b vs qwen3:1.7b: full suite, 8 essays

Both runs use the current engine. Columns marked "revalidated" are the stored outputs passed through the validator as it stands now (`python -m eval.run_eval --rescore <file> --revalidate`), so they show what a student would see today.

| | qwen3:4b | qwen3:1.7b |
|---|---|---|
| Mean time per review | **395 s** | **208 s** (1.9× faster) |
| Decoding speed | 3.5 tok/s | 7.2 tok/s |
| Mean output tokens | 1,388 | 1,506 |
| Overall heuristic score (revalidated) | 0.84 | 0.83 |
| grounding | 1.00 | 0.99 |
| **specificity** | **0.62** | **0.42** |
| **accuracy** (known problems found, strong passages left alone) | **0.94** | **0.81** |
| strength recognition | 0.77 | 0.96 |
| **voice preservation** | **0.81** | **0.65** |
| reflection | 0.86 | 0.86 |
| structure | 0.83 | 1.00 |
| grammar | 0.82 | 0.77 |
| prompt fit (revalidated) | 1.00 | 1.00 (0.50 before the consistency check) |
| actionability | 0.85 | 0.89 |

### What the numbers hide: a manual read of qwen3:1.7b

The overall scores are close, but the feedback is not. Reading all eight 1.7b reviews:

- **It praises almost everything.** The polished-but-shallow essay is "a powerful, introspective reflection". The 100-word sparse draft is "a clear narrative of personal growth". The high strength-recognition score comes from praising broadly, not precisely.
- **Its critiques are generic.** "Add more specific details" and "add more emotional detail" appear across essays regardless of content. Specificity is 0.42.
- **It copies templates.** It asked the prompt's own worked-example question ("What was actually said, seen, or decided at this moment?") three times in one review. The validator now removes template and repeated questions.
- **It contradicts itself.** On the Hollis supplemental it marked "describe a specific resource at Hollis" as **met** while its own weakness said the essay lacks one. The validator now downgrades a requirement that the report's own critiques say is missing; that check is why prompt fit is 1.00 when revalidated.
- **It invents settings.** Its verdict placed the city bus-route essay "in a small town". Verdict sentences mentioning places, people or names the essay doesn't contain are now removed.
- **Its advice can be wrong.** It recommended changing "nobody knowing" to "nobody knows", which breaks the sentence's meaning.

qwen3:4b is not perfect (see [evals/README.md](evals/README.md#what-a-manual-read-of-the-v3-outputs-found)), but its critiques name exact passages, find each essay's real problems, and leave strong passages alone.

## Grammar mode (3 essays: 1 clean, 1 with 9 planted errors, 1 with deliberate fragments)

Grammar mode asks only for objective spelling, grammar and punctuation fixes. The rule-based fixes (`Rule check` in the UI) run for both models.

| | qwen3:4b | qwen3:1.7b |
|---|---|---|
| Clean essay (strong_ps): false corrections | 0 | 0 |
| 9 planted errors (grammar_weak_ideas): caught | **5/9** (8 corrections shown: 6 from the model, 2 from rules) | 4/9 (6 shown: 2 from the model, 4 from rules) |
| Errors only the model caught | "cities has" → "cities have" (agreement), "Its got" → "It has" | none beyond what rules catch |
| Deliberate fragments (unconventional_structure) "corrected" | none | none |
| "its choreography" (should be "it's") caught | no | no |
| Time: clean / errors / fragments | 290 s / 466 s / 151 s | 184 s / 135 s / 149 s |

Neither model caught "everyone call it", "the tools to fix them was", or the comma splice. In grammar mode qwen3:1.7b added only rule-detectable fixes; the rest of its output was style praise ("a powerful and evocative statement"). qwen3:4b catches agreement errors that no rule can.

## phi4-mini and granite3.3:2b (4 essays: strong_ps, generic_ps, grammar_weak_ideas, ambiguous_sparse)

All four models on the same four essays, through the current validator:

| | qwen3:4b | qwen3:1.7b | phi4-mini | granite3.3:2b |
|---|---|---|---|---|
| Mean time per review | 374 s | **212 s** | 256 s | 320 s |
| Heuristic overall | **0.90** | 0.82 | 0.82 | 0.77 |
| grounding | **1.00** | 0.98 | 0.98 | 0.90 |
| specificity | 0.65 | 0.41 | **0.83** | 0.66 |
| accuracy | 0.89 | 0.65 | **0.93** | 0.54 |
| strength recognition | **0.92** | **0.92** | 0.75 | **0.92** |
| voice preservation | **0.81** | 0.75 | 0.80 | 0.70 |
| grammar | **0.89** | 0.80 | 0.86 | 0.83 |
| actionability | 0.92 | 0.85 | **0.95** | 0.64 |
| **Readiness: strong / generic / grammar-weak / sparse** | nearly ready / needs revision / needs revision / needs revision | nearly ready ×4 | needs revision ×4 | **ready / ready / ready** / nearly ready |

Only qwen3:4b placed all four essays sensibly. Reading the outputs:

- **phi4-mini (MIT)** looks strong on the heuristics, but they flatter it.
  - It told the most concrete essay in the suite that it "lacks specific details" and gave it specificity 2/5.
  - It called every essay "needs revision", including the strong one.
  - It filled only 2–4 of the 10 comprehensive dimensions, inventing some of its own ("transition", "grammar and punctuation").
  - It wrote two recommendations that were broken fragments of the JSON schema ("…insisted was 'scores': 2").
  - It "corrected" "their are" to "there is", changing the number.
  - The validator now removes leaked schema text and off-list dimensions, and a rule fix overrides the bad correction. But the misjudgements of quality can't be filtered out. It is 1.5× faster than qwen3:4b.
- **granite3.3:2b (Apache-2.0)** was the weakest.
  - It scored every dimension 4/5 regardless of the essay.
  - It rated the generic essay and the grammar-error essay "ready".
  - It asked literature-class questions ("How does the use of multiple adjectives contribute to the overall tone?") rather than revision questions.
  - It wrote analyses like "Entire draft".
  - It "corrected" "a worse fiction writer" to "a better writer", reversing the student's meaning.
  - It is slower than phi4-mini because it writes more tokens.
  - The validator now rejects meaning-changing corrections and empty analyses, and every invented detail it proposed was withheld. That is the validator working, not the model.

## Decision

- **qwen3:4b stays the default for every mode.** It is the only model tested that judged readiness correctly on every essay, its critiques name exact passages, and it catches agreement errors that rules can't. It is also the slowest: about 6.6 minutes on average, roughly 8–9 minutes for a 650-word essay on this hardware.
- **qwen3:1.7b stays in the catalog as the light tier, for grammar and proofreading only.** It is 1.9× faster. In grammar mode with rule checks it catches most of what qwen3:4b catches (4/9 vs 5/9), but it misses agreement errors. Its editorial feedback is too generic to trust, and the mode picker warns students when it is active. **Grammar is not routed to it automatically.** The speed gain on a grammar review (about 1–5 minutes) is not worth missing errors, and "never trade analysis for speed" applies.
- **phi4-mini and granite3.3:2b are not added as recommended models.** Both have permissive licences and both run, but neither judged essays as well as qwen3:4b, and neither was faster than qwen3:1.7b. Admins can still pull them (or any Ollama model) and switch. Models not evaluated by MARGIN are shown as "Not evaluated" in the admin page.
- **No model was faster without a quality cost.** On CPU, speed comes from writing fewer tokens (done: −36%) or from better hardware. See [PERFORMANCE.md](PERFORMANCE.md).
