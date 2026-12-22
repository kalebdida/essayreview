#!/bin/bash
# Put MARGIN AI on a fresh Ubuntu or Debian server (16 GB of memory for the best reviews, 8 GB at least). Run it again any time to update; your data stays.
#   sudo ./deploy/install.sh yourdomain.com you@example.com
# No domain yet? Pass "" and the server's own address is used through sslip.io, with working HTTPS.
# The email becomes the owner account and the contact address on the public privacy page (MARGIN_CONTACT_EMAIL in .env changes that).
set -euo pipefail
cd "$(dirname "$0")/.."
[ "$(id -u)" = 0 ] || { echo "Run this with sudo."; exit 1; }
mem=$(awk '/MemTotal/{print int($2/1024/1024)}' /proc/meminfo)
[ "$mem" -ge 7 ] || { echo "This server has ${mem} GB of memory. The language model needs 8 GB."; exit 1; }
# Under 14 GB the better model doesn't fit beside the database and the site.
if [ "$mem" -ge 14 ]; then model=gemma4:e4b-it-qat; else model=gemma4:e2b-it-qat; echo "With ${mem} GB of memory the smaller language model is used. 16 GB gives better reviews."; fi
if [ "$mem" -lt 12 ] && [ -z "$(swapon --show --noheadings)" ] && [ ! -e /swapfile ]; then
  echo "Adding 4 GB of swap, so updates don't run out of memory"
  if fallocate -l 4G /swapfile && chmod 600 /swapfile && mkswap /swapfile >/dev/null && swapon /swapfile; then echo "/swapfile none swap sw 0 0" >> /etc/fstab
  else rm -f /swapfile; echo "Could not add swap. Continuing without it."; fi
fi
if ! command -v docker >/dev/null; then echo "Installing Docker"; curl -fsSL https://get.docker.com | sh; fi

if [ ! -f .env ]; then
  domain="${1:-}"; email="${2:-}"
  if [ -z "$domain" ]; then ip=$(curl -4 -fsS https://api.ipify.org); domain="${ip//./-}.sslip.io"; fi
  [ -n "$email" ] || read -rp "Your email (the owner account, and the contact address on the public privacy page): " email
  rand() { head -c 96 /dev/urandom | base64 -w0 | tr -dc 'A-Za-z0-9' | cut -c "1-$1"; }
  umask 077
  printf 'MARGIN_DOMAIN=%s\nMARGIN_SECRET_KEY=%s\nPOSTGRES_PASSWORD=%s\nMARGIN_ADMIN_EMAIL=%s\nMARGIN_ADMIN_PASSWORD=%s\nMARGIN_CONTACT_EMAIL=%s\nMARGIN_LLM_MODEL=%s\n' \
    "$domain" "$(rand 56)" "$(rand 32)" "$email" "${MARGIN_FIRST_PASSWORD:-$(rand 18)7a}" "$email" "$model" > .env
  umask 022
  first=1
else
  echo "Updating"; git pull --ff-only || echo "Could not fetch a newer version. Continuing with this one."
fi
. ./.env
docker compose up -d --build
[ -d /etc/cron.d ] && echo "17 3 * * * root $(pwd)/deploy/backup.sh >/dev/null" > /etc/cron.d/margin-backup

echo "Downloading the language models (about 6 GB the first time)"
missing=""
for m in "$MARGIN_LLM_MODEL" nomic-embed-text; do
  if docker compose exec -T ollama ollama pull "$m" >/dev/null 2>&1; then echo "  $m is ready"; else echo "  $m did not download"; missing=1; fi
done

echo "Checking https://$MARGIN_DOMAIN"
for i in $(seq 1 "${MARGIN_CHECK_TRIES:-40}"); do curl -fsS -m 5 -o /dev/null "https://$MARGIN_DOMAIN/api/live" 2>/dev/null && up=1 && break; sleep 3; done
echo
[ -n "${first:-}" ] && echo "Your sign-in: $MARGIN_ADMIN_EMAIL with password $MARGIN_ADMIN_PASSWORD (change it in Settings)"
if [ -z "${up:-}" ]; then
  echo "MARGIN AI has started, but https://$MARGIN_DOMAIN does not answer yet."
  echo "Check that the domain points to this server and that its firewall allows ports 80 and 443. Details: docker compose logs caddy app"
  exit 1
fi
echo "MARGIN AI is running at https://$MARGIN_DOMAIN"
[ -z "$missing" ] || { echo "Reviews need the models that did not download. Run this script again to retry."; exit 1; }
