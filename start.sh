#!/usr/bin/env bash
# MARGIN AI — one-command setup and startup.
#
#   ./start.sh            install what's missing, check everything, start backend + frontend (production build)
#   ./start.sh --dev      same, with hot reload
#   ./start.sh --check    only run the checks and print what to fix; starts nothing
#
# Environment overrides: MARGIN_API_PORT (default 8000), MARGIN_WEB_PORT (default 3000),
# MARGIN_SKIP_MODEL_PULL=1 (never download models automatically).
# Logs: backend/data/logs/{backend,frontend,ollama}.log. Secrets are never printed.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
MODE="${1:-}"
API_PORT="${MARGIN_API_PORT:-8000}"
WEB_PORT="${MARGIN_WEB_PORT:-3000}"
red() { printf "\033[31m✗ %s\033[0m\n" "$*"; }; green() { printf "\033[32m✓ %s\033[0m\n" "$*"; }
note() { printf "\033[33m• %s\033[0m\n" "$*"; }; fix() { printf "    → %s\n" "$*"; }
FAILED=0; WARNED=0
fail() { red "$1"; shift; for f in "$@"; do fix "$f"; done; FAILED=1; }
warn() { note "$1"; shift; for f in "$@"; do fix "$f"; done; WARNED=1; }
port_busy() { (exec 3<>/dev/tcp/127.0.0.1/"$1") 2>/dev/null; }

echo "MARGIN AI startup checks"

# ---------- toolchain ----------
if command -v python3 >/dev/null && python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3,11) else 1)'; then
  green "Python $(python3 -c 'import platform; print(platform.python_version())')"
else
  fail "Python 3.11 or newer is required." "Install it from https://www.python.org/downloads/ (or your package manager), then re-run ./start.sh"
fi
if command -v node >/dev/null && node -e 'process.exit(parseInt(process.versions.node) >= 20 ? 0 : 1)'; then
  green "Node.js $(node -v)"
else
  fail "Node.js 20 or newer is required." "Install the LTS release from https://nodejs.org/, then re-run ./start.sh"
fi
command -v npm >/dev/null || fail "npm was not found." "It ships with Node.js; reinstall Node.js from https://nodejs.org/"
command -v curl >/dev/null || fail "curl was not found." "Install curl with your package manager (it is used for health checks)."
[ "$FAILED" = 1 ] && { echo; red "Fix the items above and run ./start.sh again."; exit 1; }

# ---------- backend dependencies + env ----------
cd "$ROOT/backend"
if [ ! -x .venv/bin/python ]; then
  if [ "$MODE" = "--check" ]; then fail "Backend virtualenv missing (backend/.venv)." "Run ./start.sh once without --check to create it."
  else
    note "Creating Python virtualenv (first run)…"
    python3 -m venv .venv || { fail "Could not create a virtualenv." "On Debian/Ubuntu: sudo apt install python3-venv"; exit 1; }
  fi
fi
if [ -x .venv/bin/python ]; then
  if [ ! -f .venv/.deps-ok ] || [ requirements.txt -nt .venv/.deps-ok ]; then
    if [ "$MODE" = "--check" ]; then warn "Backend dependencies are out of date." "Run ./start.sh to install them."
    else
      note "Installing backend dependencies (a few minutes the first time)…"
      mkdir -p data/logs
      if .venv/bin/pip install -q --upgrade pip >data/logs/pip.log 2>&1 && .venv/bin/pip install -q -r requirements.txt >>data/logs/pip.log 2>&1; then
        touch .venv/.deps-ok; green "Backend dependencies installed"
      else
        fail "Backend dependency install failed." "See backend/data/logs/pip.log for the error." "Check your internet connection, then re-run ./start.sh"; exit 1
      fi
    fi
  else
    green "Backend dependencies"
  fi
fi
if [ ! -f .env ]; then
  if [ "$MODE" = "--check" ]; then warn "backend/.env does not exist yet." "Run ./start.sh to create it with a random secret."
  else
    cp .env.example .env
    SECRET=$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')
    sed -i.bak "s|^MARGIN_SECRET_KEY=.*|MARGIN_SECRET_KEY=$SECRET|" .env && rm -f .env.bak
    MEM=$(awk '/MemTotal/{print int($2/1024/1024)}' /proc/meminfo 2>/dev/null || echo $(($(sysctl -n hw.memsize 2>/dev/null || echo 17179869184) / 1073741824)))
    if [ "${MEM:-16}" -lt 14 ]; then sed -i.bak "s|^MARGIN_LLM_MODEL=.*|MARGIN_LLM_MODEL=gemma4:e2b-it-qat|" .env && rm -f .env.bak; note "This computer has ${MEM} GB of memory, so the smaller model is used."; fi
    chmod 600 .env; green "Created backend/.env with a random secret (not shown)"
  fi
else
  if grep -qE '^MARGIN_SECRET_KEY=(replace-with|change-me)' .env; then
    warn "MARGIN_SECRET_KEY in backend/.env is still the placeholder." "Replace it with a long random value (python3 -c 'import secrets; print(secrets.token_urlsafe(48))')."
  else green "backend/.env present"; fi
fi
envval() { [ -f .env ] && grep -E "^$1=" .env | tail -1 | cut -d= -f2- ; }
mkdir -p data/logs && chmod 700 data

# ---------- database + migrations ----------
if [ -x .venv/bin/python ] && [ -f .venv/.deps-ok ]; then
  if DBMSG=$(.venv/bin/python - <<'PY' 2>&1
from sqlalchemy import text
from app.db import engine
with engine.connect() as c:
    c.execute(text("select 1"))
print(engine.url.render_as_string(hide_password=True))
PY
  ); then
    green "Database reachable ($(echo "$DBMSG" | tail -1 | sed -E 's|//[^@]*@|//***@|'))"
    if [ "$MODE" = "--check" ]; then
      if .venv/bin/alembic check >/dev/null 2>&1; then green "Database schema up to date"; else warn "Database migrations pending." "Run ./start.sh (it applies them) or: cd backend && .venv/bin/alembic upgrade head"; fi
    elif .venv/bin/alembic upgrade head >data/logs/migrate.log 2>&1; then
      green "Database migrations applied"
    else
      fail "Database migration failed." "See backend/data/logs/migrate.log" "If you changed MARGIN_DATABASE_URL, check the server is running and the user can create tables."
    fi
  else
    fail "Cannot connect to the database." "Check MARGIN_DATABASE_URL in backend/.env (SQLite needs no setup; PostgreSQL must be running)." \
         "Detail: $(echo "$DBMSG" | tail -1 | sed -E 's|//[^@]*@|//***@|' | cut -c1-160)"
  fi
fi

# ---------- local AI (Ollama). Never fatal: writing and editing work without it. ----------
MODEL=$(envval MARGIN_LLM_MODEL); MODEL=${MODEL:-gemma4:e4b-it-qat}
EMB=$(envval MARGIN_EMBEDDING_MODEL); EMB=${EMB:-nomic-embed-text}
OLLAMA_URL=$(envval MARGIN_OLLAMA_URL); OLLAMA_URL=${OLLAMA_URL:-http://127.0.0.1:11434}
AI_OK=0
if ! curl -fs "$OLLAMA_URL/api/version" >/dev/null 2>&1; then
  if command -v ollama >/dev/null && [ "$MODE" != "--check" ]; then
    note "Starting Ollama…"; (OLLAMA_NUM_PARALLEL=2 LLAMA_ARG_CACHE_RAM=0 LLAMA_ARG_SPEC_TYPE=ngram-cache nohup ollama serve >data/logs/ollama.log 2>&1 &)
    for _ in $(seq 1 20); do curl -fs "$OLLAMA_URL/api/version" >/dev/null 2>&1 && break; sleep 1; done
  fi
fi
if curl -fs "$OLLAMA_URL/api/version" >/dev/null 2>&1; then
  green "Ollama running at $OLLAMA_URL"
  AI_OK=1
  TAGS=$(curl -fs "$OLLAMA_URL/api/tags" || echo "")
  for M in "$MODEL" "$EMB"; do
    if echo "$TAGS" | grep -q "\"name\":\"$M\(:latest\)\?\""; then green "Model $M installed"
    elif [ "$MODE" = "--check" ] || [ "${MARGIN_SKIP_MODEL_PULL:-0}" = 1 ]; then
      warn "Model $M is not installed." "Run: ollama pull $M"; AI_OK=0
    else
      note "Downloading model $M once (several GB)…"
      if ollama pull "$M"; then green "Model $M installed"; else warn "Could not download $M." "Run: ollama pull $M (check your connection and disk space)"; AI_OK=0; fi
    fi
  done
else
  if command -v ollama >/dev/null; then
    warn "Ollama is installed but not responding at $OLLAMA_URL." "Start it with: ollama serve   (or open the Ollama app). Reviews won't run until it is up."
  else
    warn "Ollama is not installed, so reviews can't run (writing and editing still work)." "Install it from https://ollama.com/download, then run: ollama pull $MODEL && ollama pull $EMB"
  fi
fi

# ---------- frontend ----------
cd "$ROOT/frontend"
if [ ! -d node_modules ] || [ package-lock.json -nt node_modules/.package-lock.json ]; then
  if [ "$MODE" = "--check" ]; then warn "Frontend dependencies missing or outdated." "Run ./start.sh to install them."
  else
    note "Installing frontend dependencies (a few minutes the first time)…"
    if npm ci --no-audit --no-fund >"$ROOT/backend/data/logs/npm.log" 2>&1; then green "Frontend dependencies installed"
    else fail "Frontend dependency install failed." "See backend/data/logs/npm.log" "Check your internet connection, then re-run ./start.sh"; fi
  fi
else
  green "Frontend dependencies"
fi

# ---------- ports ----------
for P in "$API_PORT" "$WEB_PORT"; do
  if port_busy "$P"; then fail "Port $P is already in use." "Stop the program using it, or choose another: MARGIN_API_PORT=8001 MARGIN_WEB_PORT=3001 ./start.sh"; fi
done

echo
if [ "$FAILED" = 1 ]; then red "Startup checks failed. Fix the items marked ✗ above."; exit 1; fi
if [ "$MODE" = "--check" ]; then
  [ "$WARNED" = 1 ] && note "Checks finished with warnings (see •)." || green "All checks passed."
  exit 0
fi

# ---------- start ----------
LOGS="$ROOT/backend/data/logs"
PIDS=()
kill_tree() { local c; for c in $(pgrep -P "$1" 2>/dev/null); do kill_tree "$c"; done; kill "$1" 2>/dev/null; }
STOPPED=0
cleanup() {
  [ "$STOPPED" = 1 ] && return; STOPPED=1
  echo; note "Stopping MARGIN AI…"
  for p in "${PIDS[@]:-}"; do [ -n "$p" ] && kill_tree "$p"; done
  wait 2>/dev/null; green "Stopped."
}
trap cleanup EXIT INT TERM

cd "$ROOT/backend"
if [ "$MODE" = "--dev" ]; then
  .venv/bin/uvicorn app.main:app --reload --port "$API_PORT" >"$LOGS/backend.log" 2>&1 & PIDS+=($!)
else
  .venv/bin/uvicorn app.main:app --port "$API_PORT" >"$LOGS/backend.log" 2>&1 & PIDS+=($!)
fi
cd "$ROOT/frontend"
export MARGIN_API_URL="http://127.0.0.1:$API_PORT"
if [ "$MODE" = "--dev" ]; then
  ./node_modules/.bin/next dev -p "$WEB_PORT" >"$LOGS/frontend.log" 2>&1 & PIDS+=($!)
else
  # The /api proxy target is fixed at build time, so rebuild when sources or the backend port change.
  if [ ! -f .next/BUILD_ID ] || [ -n "$(find src package.json next.config.* -newer .next/BUILD_ID 2>/dev/null | head -1)" ] \
     || [ "$(cat .next/.margin-api-url 2>/dev/null)" != "$MARGIN_API_URL" ]; then
    note "Building the frontend (about a minute)…"
    npm run build >"$LOGS/frontend-build.log" 2>&1 || { red "Frontend build failed."; fix "See backend/data/logs/frontend-build.log"; exit 1; }
    echo "$MARGIN_API_URL" > .next/.margin-api-url
  fi
  ./node_modules/.bin/next start -p "$WEB_PORT" >"$LOGS/frontend.log" 2>&1 & PIDS+=($!)
fi

note "Waiting for services…"
API_UP=0; WEB_UP=0
for _ in $(seq 1 60); do
  [ $API_UP = 0 ] && curl -fs "http://127.0.0.1:$API_PORT/api/health" >/dev/null 2>&1 && API_UP=1
  [ $WEB_UP = 0 ] && curl -fs -o /dev/null "http://127.0.0.1:$WEB_PORT/" 2>/dev/null && WEB_UP=1
  [ $API_UP = 1 ] && [ $WEB_UP = 1 ] && break
  sleep 1
done
[ $API_UP = 1 ] && green "Backend healthy   http://127.0.0.1:$API_PORT/api/health" || { red "Backend did not become healthy."; fix "See backend/data/logs/backend.log"; exit 1; }
[ $WEB_UP = 1 ] && green "Frontend healthy  http://localhost:$WEB_PORT" || { red "Frontend did not respond."; fix "See backend/data/logs/frontend.log"; exit 1; }
if [ $AI_OK = 1 ]; then green "Reviews ready (model $MODEL)"; else note "Reviews unavailable until Ollama and the model are ready (see above). Everything else works."; fi
echo
green "MARGIN AI is running → http://localhost:$WEB_PORT"
note "The first account you register becomes the administrator. Press Ctrl+C to stop."
wait
