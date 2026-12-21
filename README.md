# MARGIN AI
**Write with intention. Revise with purpose.**

MARGIN AI is an independent, AI-powered college admissions essay review and writing-improvement platform. It works like a rigorous editor and writing coach. Every comment quotes the student's own text and is checked against it after generation (invented people, events and misquotes are removed), students stay in control of every change, and all inference runs on **locally hosted open-weight models**. There are no paid AI APIs.

> Free beta. No payments are implemented. Local inference uses real hardware, so reviews are quota-limited.

## Quick start (laptop)

Requirements: Python 3.11+, Node 20+, [Ollama](https://ollama.com/download). 16 GB RAM is recommended. CPU-only works.

```bash
./start.sh          # installs deps, creates backend/.env with a random secret, runs migrations,
                    # starts Ollama if needed, pulls qwen3:4b + nomic-embed-text once, builds and serves
./start.sh --dev    # hot-reload development mode
```

Open http://localhost:3000. **The first account you register becomes the administrator.** API docs: http://localhost:8000/api/docs.

## What's inside

| Area | Where |
|---|---|
| FastAPI backend, SQLAlchemy models, Alembic migrations | `backend/app`, `backend/alembic` |
| Local LLM provider abstraction (Ollama) + model catalog | `backend/app/llm` |
| Review engine: 12 modes, deterministic text analysis, constrained JSON, quote validation, injection defenses | `backend/app/analysis` |
| Knowledge ingestion (PDF/DOCX/TXT/MD/HTML/URL), section-aware chunking, local embeddings, Chroma vector store, hybrid BM25 + semantic retrieval | `backend/app/knowledge` |
| Queue, quotas, feature flags, writing profile | `backend/app/services` |
| Seeded Writing Academy (38 original modules) + 12 Principle Cards (ids `C1`…) | `backend/app/seed` |
| Evaluation harness + fictional fixtures | `backend/eval` |
| Next.js App Router frontend (Tailwind, TipTap, R3F hero, Framer Motion) | `frontend/src` |
| Tests: pytest (API/unit/integration/real-model) and Playwright (E2E + mobile) | `backend/tests`, `frontend/e2e` |

## Docs
- [User guide](docs/USER_GUIDE.md)
- [Knowledge management guide](docs/KNOWLEDGE_GUIDE.md): adding your resources without code
- [Setup and troubleshooting](docs/SETUP.md): requirements, environment variables, database, common failures
- [Model configuration guide](docs/MODELS.md) and [model comparison](docs/MODEL_COMPARISON.md)
- [Performance report](docs/PERFORMANCE.md): where review time goes, before and after
- [Evaluation results](docs/evals/README.md): eight fictional essays, ten dimensions, stored outputs
- [Deployment](docs/DEPLOYMENT.md)
- [Architecture & methodology](docs/ARCHITECTURE.md)
- [Project status, known issues, remaining work](docs/STATUS.md)

## Testing
```bash
cd backend && . .venv/bin/activate
python -m pytest -m "not slow"        # 100 API/unit/integration/grounding tests (SQLite; set MARGIN_TEST_DATABASE_URL for Postgres)
python -m pytest -m slow              # real local-model review incl. prompt-injection (needs qwen3:1.7b)
python -m eval.run_eval --model qwen3:4b   # review-quality eval, 8 fictional essays (~55 min on CPU); see docs/evals
cd ../frontend && npx playwright test --trace off   # E2E against a running ./start.sh
```
