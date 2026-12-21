#!/bin/bash
# One file holds everything: accounts, essays, reviews, your books, and what was learned from them. Keeps the last 14.
# Copy the newest one off the server now and then: a backup on the same disk doesn't survive that disk.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
mkdir -p backups
out="backups/margin-$(date +%Y%m%d-%H%M%S).dump"
docker compose exec -T db pg_dump -U margin -Fc margin > "$out.part" && mv "$out.part" "$out"
ls -1t backups/margin-*.dump | tail -n +15 | xargs -r rm --
echo "Saved $out ($(du -h "$out" | cut -f1)). To restore: docker compose exec -T db pg_restore -U margin -d margin --clean --if-exists < $out"
