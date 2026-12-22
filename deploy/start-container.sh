#!/bin/bash
# Update the database, then run the API and the website together. If either one stops, the container stops and Docker restarts it.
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
# Updating the tables signs nothing, so it may run before there is a signing key ("setup"). The website itself still refuses to start without one.
MARGIN_ENV=setup python -m app.services.database_ready
MARGIN_ENV=setup alembic upgrade head || { echo "The database's tables could not be updated."; exit 1; }
# No MARGIN_SECRET_KEY given: make one the first time and keep it in the database.
if [ -z "${MARGIN_SECRET_KEY:-}" ]; then
  MARGIN_SECRET_KEY=$(MARGIN_ENV=setup python -m app.services.signing_key)
  export MARGIN_SECRET_KEY
fi
# One API process on purpose: the review queue and the reading worker live inside it.
# The private ranges are Docker's own network: without them every visitor would seem to come from the web server's address and share one request limit.
uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log \
  --forwarded-allow-ips "127.0.0.1,10.0.0.0/8,172.16.0.0/12,192.168.0.0/16" &
api=$!
# The website opens when the API is ready. Whoever wakes a sleeping site then waits for all of it, instead of meeting half of it.
until (exec 3<>/dev/tcp/127.0.0.1/8000) 2>/dev/null || ! kill -0 "$api" 2>/dev/null; do sleep 0.3; done
(cd /app/web && HOSTNAME=0.0.0.0 exec node server.js) &
wait -n
