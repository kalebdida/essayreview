# Setup, startup and troubleshooting

**Want it online for real people? Use [DEPLOYMENT.md](DEPLOYMENT.md) instead: one command on a server.** This page is for running MARGIN on your own computer, mainly for development.

Here everything runs on your machine: a FastAPI backend, a Next.js frontend, and [Ollama](https://ollama.com) for the local model. Nothing is sent to a cloud AI service.

## 1. Install the prerequisites

| Requirement | Version | Check | Install |
|---|---|---|---|
| Python | 3.11 or newer | `python3 --version` | python.org, or your package manager. Debian/Ubuntu also need `sudo apt install python3-venv`. |
| Node.js + npm | 20 or newer | `node -v` | The LTS release from nodejs.org |
| Ollama | Any recent version | `ollama --version` | ollama.com/download |
| curl | Any | `curl --version` | Your package manager (used for health checks) |
| tesseract | Optional | `tesseract --version` | `sudo apt install tesseract-ocr` or `brew install tesseract`. Needed to read scanned pages and photos. |

Hardware: 16 GB RAM is recommended. A GPU is not needed. On 4 CPU cores, a full review takes about two minutes (see [PERFORMANCE.md](PERFORMANCE.md)).

## 2. Download the models (once)

`./start.sh` downloads these automatically. To do it yourself, for example on a metered connection:

```bash
ollama pull gemma4:e4b-it-qat   # review model, ~6 GB (default; with less than 16 GB of memory use gemma4:e2b-it-qat)
ollama pull nomic-embed-text    # embeddings for the knowledge library, ~275 MB
ollama pull qwen3:1.7b          # optional, ~1.4 GB: faster, proofreading and grammar only (see MODELS.md)
```

Set `MARGIN_SKIP_MODEL_PULL=1` to stop `start.sh` from downloading anything.

## 3. Start

```bash
./start.sh            # first run installs everything; later runs start in seconds
./start.sh --dev      # hot-reload mode for development
./start.sh --check    # check everything and say what to fix, without starting anything
```

On the first run, `start.sh`:

1. checks Python, Node, npm and curl;
2. creates `backend/.venv` and installs the backend dependencies;
3. creates `backend/.env` with a random secret (never printed) and permissions `600`;
4. connects to the database and applies migrations;
5. starts Ollama if it isn't running, and pulls the configured models if they're missing;
6. installs the frontend dependencies (`npm ci`) and builds the frontend;
7. checks that ports 8000 and 3000 are free;
8. starts both services and waits until both pass a health check.

Then open http://localhost:3000. **The first account you register becomes the administrator.**

If a step fails, `start.sh` stops, marks the problem with ✗ and prints the fix. Ollama problems are warnings, not failures: writing, editing, versions and the library all work without it. Only reviews need the model.

Different ports: `MARGIN_API_PORT=8001 MARGIN_WEB_PORT=3001 ./start.sh`. The frontend is rebuilt automatically when the backend port changes.

## 4. Stop

Press **Ctrl+C** in the terminal running `start.sh`. This stops the backend and frontend. Ollama keeps running, because other apps may use it; run `ollama stop gemma4:e4b-it-qat` to free the model's memory straight away. Otherwise it unloads 30 minutes after its last use (`MARGIN_LLM_KEEP_ALIVE`).

If a review was running when the server stopped, it is marked "interrupted" on the next start. It doesn't count against the quota and can be run again. The essay itself is never affected.

## 5. Database

- **Default:** SQLite at `backend/data/margin.db`. There's nothing to set up.
- **PostgreSQL** (what the server setup uses): set `MARGIN_DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/margin` in `backend/.env`, create the empty database, and run `./start.sh`. With the pgvector extension installed, vectors are stored in the database too. Migrations are applied automatically. To migrate by hand: `cd backend && .venv/bin/alembic upgrade head`.
- **Backups:** copy `backend/data/` (database and vector index) while the app is stopped, or use `pg_dump` for PostgreSQL. Uploaded books are stored inside the database.
- **Moving from SQLite to PostgreSQL:** there is no automatic copy. Send your files again on the new server.
- **Reset:** stop the app and delete `backend/data/`. Every account, essay and review is lost.

## 6. Environment variables (`backend/.env`)

| Variable | Default | Meaning |
|---|---|---|
| `MARGIN_ENV` | `development` | Set to `production` to enforce a strong secret |
| `MARGIN_SECRET_KEY` | random (generated) | Signs login sessions. Keep it secret, and use at least 32 characters in production. |
| `MARGIN_DATABASE_URL` | SQLite in `backend/data` | Database connection string |
| `MARGIN_DATA_DIR` | `backend/data` | SQLite database, vector index, logs, evals |
| `MARGIN_VECTOR_BACKEND` | `auto` | `auto` picks pgvector on PostgreSQL and Chroma on SQLite. Also `pgvector`, `chroma`, `numpy`. |
| `MARGIN_CORS_ORIGINS` | `http://localhost:3000` | Only needed if the API is called from another origin |
| `MARGIN_OLLAMA_URL` | `http://127.0.0.1:11434` | Where Ollama listens |
| `MARGIN_LLM_MODEL` | `gemma4:e4b-it-qat` | Default review model (admins can switch it in the app) |
| `MARGIN_LLM_NUM_CTX` | `12288` | Context window. It is raised automatically for very long essays. |
| `MARGIN_LLM_MAX_OUTPUT_TOKENS` | `3072` | Upper bound on a report's length |
| `MARGIN_LLM_TIMEOUT_SECONDS` | `900` | How long to wait for Ollama before giving up |
| `MARGIN_LLM_KEEP_ALIVE` | `30m` | How long the model stays loaded after a review |
| `MARGIN_EMBEDDING_MODEL` | `nomic-embed-text` | Embeddings for the knowledge library |
| `MARGIN_DEFAULT_REVIEW_QUOTA` | `30` | Reviews per user per rolling 30 days |
| `MARGIN_SECOND_LOOKS_PER_DAY` | `40` | Questions about a single passage per user in 24 hours |
| `MARGIN_QUESTIONS_PER_DAY` | `30` | Questions to the books in the library per user in 24 hours |
| `MARGIN_REVIEW_CONCURRENCY` | `1` | Reviews processed at once. Keep this at 1 on a laptop: two at once roughly halve the speed of each. |
| `MARGIN_MAX_ESSAY_WORDS` | `2500` | Longest essay accepted |
| `MARGIN_REQUIRE_INVITE_CODE` | `false` | Require an invite code to register |
| `MARGIN_BOOTSTRAP_ADMIN_EMAIL` / `_PASSWORD` | unset | Creates an administrator at the start if no account has this address. Also the way back in for an owner who is locked out ([DEPLOYMENT.md](DEPLOYMENT.md)) |
| `MARGIN_ACCESS_TOKEN_MINUTES` | `10080` (7 days) | How long a login lasts |
| `MARGIN_MAX_UPLOAD_MB` | `100` | Largest file accepted. The website and Caddy stop at 110 MB, so raise those too if you go higher. |
| `MARGIN_RATE_LIMIT_PER_MINUTE` | `120` | API requests per IP address per minute (login and register are fixed at 10) |
| `MARGIN_LLM_PROVIDER` | `ollama` | Only `ollama` is implemented. There is no cloud provider. |

Startup variables (not in `.env`): `MARGIN_API_PORT`, `MARGIN_WEB_PORT`, `MARGIN_SKIP_MODEL_PULL`.

## 7. Logs

`backend/data/logs/` holds `backend.log`, `frontend.log`, `frontend-build.log`, `ollama.log`, `pip.log`, `npm.log` and `migrate.log`.

Essay text is not written to these logs. Request logs contain URLs, which carry ids rather than content. Admin-visible error records have essay passages removed. The database URL is printed with its password masked, and the secret key is never printed.

## 8. Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `✗ Python 3.11 or newer is required` | Install a newer Python. Check that `python3` points to it. |
| `Could not create a virtualenv` | Debian/Ubuntu: `sudo apt install python3-venv` |
| `Backend dependency install failed` | Read `backend/data/logs/pip.log`. It is usually a network problem or a missing C compiler for a wheel. Retry `./start.sh`. |
| `Port 8000 is already in use` | Another program, or an old MARGIN process, is using it. Stop it (`lsof -i :8000`) or set `MARGIN_API_PORT`. |
| `Cannot connect to the database` | Check `MARGIN_DATABASE_URL`, and that PostgreSQL is running and reachable. |
| `Ollama is installed but not responding` | Run `ollama serve` in another terminal, or open the Ollama app. Then try the review again. |
| A review fails with "Model 'gemma4:e4b-it-qat' is not installed" | `ollama pull gemma4:e4b-it-qat` |
| A review fails with "didn't produce a valid report after two attempts" | The model's output failed validation twice. Nothing was saved, and the review isn't counted against the quota. Run it again. If it keeps happening with `qwen3:1.7b`, switch back to `gemma4:e4b-it-qat` (Admin → AI model). |
| Reviews are very slow | Make sure only one review runs at a time and no other heavy program is using the CPU. The first review after a restart also loads the model (10–60 s). See PERFORMANCE.md. |
| The machine runs out of memory | If you start Ollama yourself, start it with `OLLAMA_NUM_PARALLEL=2 LLAMA_ARG_CACHE_RAM=0 LLAMA_ARG_SPEC_TYPE=ngram-cache ollama serve`. Otherwise it keeps up to 8 GB of past prompts in memory. (`start.sh` and the server setup already do this.) You can also use `qwen3:1.7b` for proofreading and grammar, or close other apps. gemma4:e4b-it-qat needs about 4–5 GB while it is loaded. |
| `Frontend build failed` | Read `backend/data/logs/frontend-build.log`. Delete `frontend/.next` and retry. |
| `--check` says "Database migrations pending" | Run `./start.sh`, which applies them, or `cd backend && .venv/bin/alembic upgrade head`. |
