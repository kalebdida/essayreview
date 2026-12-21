# Deployment

## Topology
Browser → Next.js (port 3000, proxies `/api/*`) → FastAPI (port 8000) → PostgreSQL + Chroma (local disk) + Ollama (port 11434). Keep FastAPI and Ollama off the public internet; expose only Next.js behind a TLS reverse proxy such as Caddy or nginx.

## Production checklist
1. `MARGIN_ENV=production`. The app refuses to start without `MARGIN_SECRET_KEY` of 32+ random characters. Production also enables secure cookies and disables `/api/docs`.
2. PostgreSQL: `pip install` already includes `psycopg`; set `MARGIN_DATABASE_URL=postgresql+psycopg://user:pass@host/db`, then run `alembic upgrade head`. The test suite and migration have been verified on PostgreSQL 16.
3. `MARGIN_CORS_ORIGINS=https://your-domain`. Set `MARGIN_API_URL` for the Next.js server if FastAPI is on another host.
4. Persist `backend/data/` (uploads, Chroma, evals) with permissions `700`, and back it up along with the database.
5. Run under a supervisor (systemd units or Docker Compose below).
6. Quotas and concurrency are set in Admin → Settings. Turn on invitation codes for controlled beta access.

## Docker Compose (optional)
`docker-compose.yml` runs Postgres and Ollama. The app services can run on the host with `./start.sh`, or you can containerise them in the same way. Docker is not required for laptop use.

## Scaling notes
- The review queue is **in-process** (asyncio semaphore). Run a **single** FastAPI worker process. To scale horizontally, replace `services/queue.py` with a shared queue (e.g. Redis/RQ) — the engine is already decoupled.
- Rate limiting is in-memory per process; use the reverse proxy for global limits.
- GPU servers: point `MARGIN_OLLAMA_URL` at a GPU Ollama host and raise concurrency.
- Monetisation later: `users.plan` and per-user quotas are the entitlement hooks; no billing code exists.
