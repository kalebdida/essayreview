#!/bin/bash
# Put MARGIN AI on a fresh Ubuntu or Debian server (8 GB of memory or more). Safe to run again: it updates and keeps your data.
#   sudo ./deploy/install.sh yourdomain.com you@example.com
# No domain yet? Leave it out and the server's own address is used through sslip.io, with working HTTPS.
set -euo pipefail
cd "$(dirname "$0")/.."
[ "$(id -u)" = 0 ] || { echo "Run this with sudo."; exit 1; }
mem=$(awk '/MemTotal/{print int($2/1024/1024)}' /proc/meminfo)
[ "$mem" -ge 7 ] || { echo "This server has ${mem} GB of memory. The language model needs 8 GB."; exit 1; }
if ! command -v docker >/dev/null; then echo "Installing Docker"; curl -fsSL https://get.docker.com | sh; fi

if [ ! -f .env ]; then
  domain="${1:-}"; email="${2:-}"
  if [ -z "$domain" ]; then ip=$(curl -4 -fsS https://api.ipify.org); domain="${ip//./-}.sslip.io"; fi
  [ -n "$email" ] || read -rp "Your email (this becomes the owner account): " email
  rand() { head -c 48 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c "$1"; }
  umask 077
  pass="$(rand 18)7a"
  printf 'MARGIN_DOMAIN=%s\nMARGIN_SECRET_KEY=%s\nPOSTGRES_PASSWORD=%s\nMARGIN_ADMIN_EMAIL=%s\nMARGIN_ADMIN_PASSWORD=%s\nMARGIN_CONTACT_EMAIL=%s\nMARGIN_LLM_MODEL=qwen3:4b\n' \
    "$domain" "$(rand 56)" "$(rand 32)" "$email" "$pass" "$email" > .env
  first=1
fi
. ./.env
docker compose up -d --build
echo "Downloading the language model (about 3 GB the first time)"
for m in "$MARGIN_LLM_MODEL" qwen3:1.7b nomic-embed-text; do docker compose exec -T ollama ollama pull "$m" >/dev/null; echo "  $m ready"; done
cron="/etc/cron.d/margin-backup"
[ -d /etc/cron.d ] && echo "17 3 * * * root $(pwd)/deploy/backup.sh >/dev/null" > "$cron"
echo; echo "MARGIN AI is running at https://$MARGIN_DOMAIN"
[ -n "${first:-}" ] && echo "Sign in as $MARGIN_ADMIN_EMAIL with this password, then change it in Settings: $MARGIN_ADMIN_PASSWORD"
exit 0
