#!/bin/bash
# Run the API (app/serve.py, which also updates the database) and the website together. If either one stops, the container stops and Docker restarts it.
set -euo pipefail
cd /app/backend
if [ -z "${MARGIN_DATABASE_URL:-}" ]; then
  echo "MARGIN_DATABASE_URL is not set. Without a database everything would be lost at the next restart, so MARGIN doesn't start."; exit 1
fi
if [ "${MARGIN_LLM_PROVIDER:-}" = hosted ] && [ -z "${MARGIN_HOSTED_API_KEY:-}" ]; then
  echo "MARGIN_HOSTED_API_KEY is not set yet: the site works, but reviews can't be written."
elif [ "${MARGIN_LLM_PROVIDER:-}" = hosted ] && [ "${MARGIN_HOSTED_SERVICE:-cloudflare}" = cloudflare ] && [ -z "${MARGIN_HOSTED_URL:-}${MARGIN_CLOUDFLARE_ACCOUNT_ID:-}" ]; then
  echo "MARGIN_CLOUDFLARE_ACCOUNT_ID is not set yet: the site works, but reviews can't be written."
fi
python -m app.serve &
api=$!
# The website opens when the API is ready. Whoever wakes a sleeping site then waits for all of it, instead of meeting half of it.
until (exec 3<>/dev/tcp/127.0.0.1/8000) 2>/dev/null; do
  kill -0 "$api" 2>/dev/null || { wait "$api"; exit; }
  sleep 0.3
done
(cd /app/web && HOSTNAME=0.0.0.0 exec node server.js) &
wait -n
