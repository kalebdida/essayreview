#!/bin/bash
# Update the database, then run the API and the website together. If either one stops, the container stops and Docker restarts it.
set -euo pipefail
cd /app/backend
for i in $(seq 1 30); do
  alembic upgrade head && break
  [ "$i" = 30 ] && { echo "The database could not be reached or updated. Check MARGIN_DATABASE_URL."; exit 1; }
  echo "Waiting for the database ($i/30)"; sleep 2
done
# One API process on purpose: the review queue and the reading worker live inside it.
uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log &
(cd /app/web && HOSTNAME=0.0.0.0 exec node server.js) &
wait -n
