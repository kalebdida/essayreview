# Model configuration guide

MARGIN talks only to a **local Ollama runtime** through a provider abstraction (`backend/app/llm`). If Ollama or the model is unavailable, reviews fail with a clear message. **There is no cloud fallback.**

## Default: `qwen3:4b` (Apache-2.0)
Chosen for the reference laptop (i7-1255U, 16 GB RAM, Iris Xe, CPU inference):
- Q4_K_M build is about 2.5 GB on disk and about 3.5 GB RAM in use, leaving room for the app and browser.
- Reliable JSON under Ollama's schema-constrained decoding; good instruction following; 32K+ context (we use 8K).
- Permissive Apache-2.0 license (verified on the model card).

### Measured performance (this build's test container: 4 vCPU, no GPU)
| Model | Task | Time |
|---|---|---|
| qwen3:4b | Comprehensive review, 190-word essay, ~2.1K output tokens | ~7.7 min |
| qwen3:1.7b | Grammar review, ~110-word essay (via the UI) | ~70–90 s |

An i7-1255U should be in the same range. **Expect several minutes for comprehensive reviews of full 650-word essays on CPU.** Focused modes are faster. Keep concurrency at 1 on a laptop.

## Catalog (Admin → Local AI & models)
| Model | License | Notes |
|---|---|---|
| qwen3:4b | Apache-2.0 | Default |
| qwen3:1.7b | Apache-2.0 | Fast fallback; noticeably shallower. In our tests it sometimes gave style comments in Grammar mode |
| qwen3:8b | Apache-2.0 | Better quality; slow on CPU |
| gemma3:4b | Gemma Terms of Use | Custom license with use restrictions; review before commercial use |
| mistral:7b | Apache-2.0 | Older; weaker structured output |
| llama3.2:3b | Llama 3.2 Community License | Attribution and acceptable-use terms |

Admins can download catalog models, switch the active model, and run an inference test (it reports tokens/s) from the UI. Switching takes effect on the next review. Other models: `ollama pull <name>`, then select them.

## Settings (`backend/.env`)
`MARGIN_LLM_MODEL`, `MARGIN_LLM_NUM_CTX` (8192), `MARGIN_LLM_MAX_OUTPUT_TOKENS` (3072), `MARGIN_LLM_TEMPERATURE` (0.3), `MARGIN_LLM_TIMEOUT_SECONDS` (900), `MARGIN_LLM_THINK` (false: Qwen3 "thinking" is disabled for speed), `MARGIN_OLLAMA_URL`, `MARGIN_EMBEDDING_MODEL` (`nomic-embed-text`, Apache-2.0), `MARGIN_EMBEDDING_PROVIDER` (`ollama` or `sentence-transformers`, which needs `pip install sentence-transformers`), `MARGIN_VECTOR_BACKEND` (`chroma` or `numpy`).

If you change the embedding model, run **Re-index all** in the knowledge base.

## Costs, honestly
Inference is free of per-token fees but not free: it uses electricity, hardware wear and, once hosted, server rent. A CPU server handles roughly one review at a time. Quotas exist for this reason.
