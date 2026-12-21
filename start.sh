#!/usr/bin/env bash
# MARGIN AI — one-command startup.  ./start.sh        production-style (built frontend)
#                                   ./start.sh --dev  hot-reload development mode
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
MODE="${1:-}"
red() { printf "\033[31m%s\033[0m\n" "$*"; }; green() { printf "\033[32m%s\033[0m\n" "$*"; }; note() { printf "\033[33m%s\033[0m\n" "$*"; }

command -v python3 >/dev/null || { red "Python 3.11+ is required."; exit 1; }
command -v node >/dev/null || { red "Node.js 20+ is required."; exit 1; }
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3,11) else 1)' || { red "Python 3.11+ is required."; exit 1; }

# --- backend ---
cd "$ROOT/backend"
if [ ! -d .venv ]; then note "Creating Python virtualenv…"; python3 -m venv .venv; fi
. .venv/bin/activate
if [ ! -f .venv/.deps-ok ] || [ requirements.txt -nt .venv/.deps-ok ]; then note "Installing backend dependencies…"; pip install -q --upgrade pip; pip install -q -r requirements.txt; touch .venv/.deps-ok; fi
if [ ! -f .env ]; then
  cp .env.example .env
  SECRET=$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')
  sed -i.bak "s|^MARGIN_SECRET_KEY=.*|MARGIN_SECRET_KEY=$SECRET|" .env && rm -f .env.bak
  chmod 600 .env; green "Created backend/.env with a random secret."
fi
mkdir -p data && chmod 700 data
alembic upgrade head >/dev/null

# --- local AI checks (never fatal: the app works without it, reviews explain the problem) ---
MODEL=$(grep -E '^MARGIN_LLM_MODEL=' .env | cut -d= -f2); MODEL=${MODEL:-qwen3:4b}
EMB=$(grep -E '^MARGIN_EMBEDDING_MODEL=' .env | cut -d= -f2); EMB=${EMB:-nomic-embed-text}
OLLAMA_URL=$(grep -E '^MARGIN_OLLAMA_URL=' .env | cut -d= -f2); OLLAMA_URL=${OLLAMA_URL:-http://127.0.0.1:11434}
if ! command -v ollama >/dev/null && ! curl -fs "$OLLAMA_URL/api/version" >/dev/null 2>&1; then
  red "Ollama is not installed. Install it from https://ollama.com/download, then re-run. (Writing/editing works; reviews will not.)"
else
  if ! curl -fs "$OLLAMA_URL/api/version" >/dev/null 2>&1; then note "Starting Ollama…"; (ollama serve >/tmp/margin-ollama.log 2>&1 &); sleep 3; fi
  TAGS=$(curl -fs "$OLLAMA_URL/api/tags" || echo "")
  for M in "$MODEL" "$EMB"; do
    if ! echo "$TAGS" | grep -q "\"$M"; then
      note "Model $M is not installed. Downloading once (this can take a while)…"
      ollama pull "$M" || red "Could not pull $M. Run 'ollama pull $M' manually."
    fi
  done
  green "Local AI ready: $MODEL (+ $EMB embeddings)"
fi

# --- frontend ---
cd "$ROOT/frontend"
if [ ! -d node_modules ]; then note "Installing frontend dependencies…"; npm install --silent; fi

cleanup() { kill 0 2>/dev/null || true; }
trap cleanup EXIT INT TERM
cd "$ROOT/backend"
if [ "$MODE" = "--dev" ]; then
  uvicorn app.main:app --reload --port 8000 &
  cd "$ROOT/frontend" && npm run dev &
else
  uvicorn app.main:app --port 8000 &
  cd "$ROOT/frontend"
  if [ ! -d .next ] || [ -n "$(find src -newer .next/BUILD_ID 2>/dev/null | head -1)" ]; then note "Building frontend…"; npm run build >/dev/null; fi
  npm run start &
fi
sleep 4
green "MARGIN AI is running →  http://localhost:3000   (API docs: http://localhost:8000/api/docs)"
note "The first account you register becomes the administrator. Press Ctrl+C to stop."
wait
