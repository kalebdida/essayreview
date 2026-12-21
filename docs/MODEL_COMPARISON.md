# Local model comparison

Recorded 2026-12-21 on the test container (Xeon 2.3 GHz, 4 vCPU, 16.5 GB RAM, no GPU), all through Ollama with Q4_K_M weights, schema-constrained JSON and thinking off. Every model here has a licence that permits this use. Each licence was checked in the licence text bundled with the model, not only on a web page.

| Model | Parameters | Licence | RAM in use (approx.) |
|---|---|---|---|
| qwen3:4b (default) | 4.0B | Apache-2.0 | 3.5 GB |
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
| grammar | 0.82 | 0.76 |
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

OTHERS_TBD

## Decision

DECISION_TBD
