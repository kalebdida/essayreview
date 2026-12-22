# Model configuration guide

MARGIN talks only to a **local Ollama runtime** through a provider abstraction (`backend/app/llm`). If Ollama or the model is unavailable, reviews fail with a clear message. **There is no cloud fallback.**

## Default: `qwen3:4b` (Apache-2.0)
Chosen for the reference laptop (i7-1255U, 16 GB RAM, Iris Xe, CPU inference):
- Q4_K_M build is about 2.5 GB on disk and about 3.5 GB RAM in use, leaving room for the app and browser.
- Reliable JSON under Ollama's schema-constrained decoding; good instruction following; 32K+ context (we use 8K).
- Permissive Apache-2.0 license (verified on the model card).

### Measured performance (test container: 4 vCPU Xeon, no GPU)
| Model | Task | Time |
|---|---|---|
| qwen3:4b | Comprehensive review, 8 fictional essays of 100–518 words | mean 395 s (232–506 s) |
| qwen3:4b | Grammar review, 3 essays | 151–466 s |
| qwen3:1.7b | Comprehensive review, same 8 essays | mean 208 s (133–317 s) |
| qwen3:1.7b | Grammar review, 3 essays | 135–184 s |

**Expect about 8–9 minutes for a comprehensive review of a full 650-word essay on qwen3:4b.** The i7-1255U reference laptop has not been measured; it should be in the same range or faster. Keep concurrency at 1 on a laptop. Details: [PERFORMANCE.md](PERFORMANCE.md) and [MODEL_COMPARISON.md](MODEL_COMPARISON.md).

### Tiers
- **Full** (qwen3:4b): every review mode.
- **Light** (qwen3:1.7b): about twice as fast, but in our evaluation its editorial feedback was generic, it praised weak drafts, and it sometimes contradicted itself. Use it only for grammar and proofreading. When a light model is active, the mode picker warns students before they run an editorial mode.

In every mode, unambiguous mechanical errors (would of, their are, missing apostrophes, compound numbers, alot) are also fixed by fixed rules, independent of the model, and marked "Rule check".

## Catalog (Admin → Local AI & models)
| Model | License | Notes |
|---|---|---|
| qwen3:4b | Apache-2.0 | Default |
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

If you change the embedding model, run **Re-index all** in the knowledge base.

## Costs, honestly
Inference is free of per-token fees but not free: it uses electricity, hardware wear and, once hosted, server rent. A CPU server handles roughly one review at a time. Quotas exist for this reason.
