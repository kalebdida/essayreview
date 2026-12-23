# Model configuration guide

MARGIN has two ways to run a model (`backend/app/llm`), chosen by `MARGIN_LLM_PROVIDER`:

- `ollama` (the default): a model on your own machine or server. Drafts stay there.
- `hosted`: an open model run by a company with an OpenAI-compatible service (Cloudflare unless you choose another), with hard daily and monthly stops. Drafts are sent there to be reviewed, and the site says so.

**Neither ever switches to the other.** If the chosen one is unavailable, or its amount for the day or the month is used up, reviews stop with a clear message.

## Hosted: Gemma 4 26B A4B (Apache-2.0)
| `MARGIN_HOSTED_SERVICE` | Also set | Model | Price per million tokens in / out |
|---|---|---|---|
| `cloudflare` (default) | `MARGIN_CLOUDFLARE_ACCOUNT_ID`, `MARGIN_HOSTED_API_KEY` | `@cf/google/gemma-4-26b-a4b-it` | $0.10 / $0.30, the first $0.11 a day free; without a paid plan it stops there |
| `deepinfra` | `MARGIN_HOSTED_API_KEY` | `google/gemma-4-26B-A4B-it` | $0.07 / $0.34, always billed |

The model can "think" before it answers. MARGIN turns that off at Cloudflare, where it is on by default and would use up the day's allowance several times faster.

A review is written as five parts at the same time ([ARCHITECTURE.md](ARCHITECTURE.md#one-answer-or-five-parts-at-once)).

Limits: `MARGIN_AI_MONTHLY_BUDGET_USD` (5) and `MARGIN_AI_DAILY_BUDGET_USD`. For another service or model: `MARGIN_HOSTED_URL`, `MARGIN_HOSTED_NAME`, `MARGIN_HOSTED_MODEL`, `MARGIN_HOSTED_EMBEDDING_MODEL`, `MARGIN_HOSTED_PRICE_IN`, `MARGIN_HOSTED_PRICE_OUT` (US dollars per million tokens). Setup: [DEPLOYMENT.md](DEPLOYMENT.md).

A hosted review reads up to 10 full passages and 12 lessons from the library, against 2 short passages and 5 lessons on a CPU, where reading more would add minutes. Eight reviews run at the same time.

Measured at Cloudflare on December 22: about 10 seconds for a review, 41 to 48 tokens a second for each part, and a better score than any local model ([MODEL_COMPARISON.md](MODEL_COMPARISON.md)). DeepInfra has not been tried.

## Local default: `gemma4:e4b-it-qat` (Apache-2.0)
Chosen on 2026-12-22 after the comparison in [MODEL_COMPARISON.md](MODEL_COMPARISON.md): about three times as fast as the old default (qwen3:4b), at the same quality score. It takes 6.1 GB on disk.

### Measured performance (test container: 4 vCPU Xeon, no GPU)
| Model | Task | Time |
|---|---|---|
| **gemma4:e4b-it-qat** | Comprehensive review, 8 fictional essays, no library | mean 128 s; first note after 28 s |
| **gemma4:e4b-it-qat** | The same with the full library, 4 of those essays | mean 161 s; first note after 37 s |
| qwen3:4b | Comprehensive review, 8 fictional essays of 100–518 words | mean 395 s (232–506 s) |
| qwen3:4b | Grammar review, 3 essays | 151–466 s |
| qwen3:1.7b | Comprehensive review, same 8 essays | mean 208 s (133–317 s) |
| qwen3:1.7b | Grammar review, 3 essays | 135–184 s |

In the real app, where the draft is read ahead while the student is still in the editor, the first problem appeared 6 seconds after pressing Run and the review was complete after 2 minutes (one essay, 45 seconds after opening it). The i7-1255U reference laptop has not been measured. Keep concurrency at 1 on a laptop. Details: [PERFORMANCE.md](PERFORMANCE.md) and [MODEL_COMPARISON.md](MODEL_COMPARISON.md).

### Tiers
- **Full** (gemma4:e4b-it-qat, qwen3:4b): every review mode.
- **Light** (qwen3:1.7b): about twice as fast, but in our evaluation its editorial feedback was generic, it praised weak drafts, and it sometimes contradicted itself. Use it only for grammar and proofreading. When a light model is active, the mode picker warns students before they run an editorial mode.

In every mode, unambiguous mechanical errors (would of, their are, missing apostrophes, compound numbers, alot) are also fixed by fixed rules, independent of the model, and marked "Rule check". So are two whole sentences joined by nothing but a comma, with a word on the other ways to mend them.

## Catalog (Admin → Local AI & models)
| Model | License | Notes |
|---|---|---|
| gemma4:e4b-it-qat | Apache-2.0 | Default |
| gemma4:e2b-it-qat | Apache-2.0 | Faster and smaller (the installer picks it for 8 GB servers); its notes are more generic |
| qwen3:4b | Apache-2.0 | The earlier default; three times slower at the same score |
| qwen3:1.7b | Apache-2.0 | Light tier: grammar and proofreading only (see [MODEL_COMPARISON.md](MODEL_COMPARISON.md)) |
| qwen3:8b | Apache-2.0 | Better quality; slow on CPU |
| gemma3:4b | Gemma Terms of Use | Custom license with use restrictions; review before commercial use |
| mistral:7b | Apache-2.0 | Older; weaker structured output |
| phi4-mini | MIT | Evaluated, not recommended: grounded but misjudged quality, skipped most dimensions |
| granite3.3:2b | Apache-2.0 | Evaluated, not recommended: rated weak drafts "ready", flat scores |
| llama3.2:3b | Llama 3.2 Community License | Attribution and acceptable-use terms |

Admins can download catalog models, switch the active model, and run an inference test (it reports tokens/s) from the UI. Switching takes effect on the next review. Other models: `ollama pull <name>`, then select them.

## Settings (`backend/.env`)
`MARGIN_LLM_MODEL`, `MARGIN_LLM_NUM_CTX` (12288), `MARGIN_LLM_MAX_OUTPUT_TOKENS` (3072), `MARGIN_LLM_TEMPERATURE` (0.3), `MARGIN_LLM_TIMEOUT_SECONDS` (900), `MARGIN_LLM_THINK` (false: Qwen3 "thinking" is disabled for speed), `MARGIN_OLLAMA_URL`, `MARGIN_EMBEDDING_MODEL` (`nomic-embed-text`, Apache-2.0), `MARGIN_EMBEDDING_PROVIDER` (`ollama` or `sentence-transformers`, which needs `pip install sentence-transformers`), `MARGIN_VECTOR_BACKEND` (`auto`, `pgvector`, `chroma` or `numpy`).

If you change the embedding model, press **Index everything again** at the end of the knowledge base page.

## Costs, honestly
Inference is free of per-token fees but not free: it uses electricity, hardware wear and, once hosted, server rent. A CPU server handles roughly one review at a time. Quotas exist for this reason.
