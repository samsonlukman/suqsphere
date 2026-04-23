#!/usr/bin/env bash
# Deploy backend to production EC2.
# - Ensures venv is not in git (already in .gitignore).
# - On server: pull, migrate, collectstatic, reload nginx, restart daphne.
#
# Usage (git root must be the Django project, i.e. suqsphere/):
#   cd /path/to/suqsphere && ./scripts/deploy-to-production.sh
#   SSH_HOST=ubuntu@suqsphere.com ./scripts/deploy-to-production.sh
#   SSH_KEY=/path/to/key.pem SSH_HOST=ubuntu@suqsphere.com ./scripts/deploy-to-production.sh
#
# Production DB (PostgreSQL): this script only runs `migrate --noinput` (forward migrations).
# It does NOT flush, drop, or reset the database. Never run migrate --fake on production unless you intend to.
# To preview SQL first: on the server, run `source venv/bin/activate && python manage.py migrate --plan`
#
# SKIP_PUSH=1  — only run remote pull / migrate / collectstatic / services (no local git push)
#
# Production Embedly (set on the server in /home/ubuntu/suqsphere/.env — never commit secrets):
#   EMBEDLY_API_KEY=              # merchant API key (x-api-key)
#   EMBEDLY_ORGANIZATION_ID=93f93c0f-3b7b-11f1-9999-0214de0002b0
#   EMBEDLY_NGN_CURRENCY_ID=NGN   # or Embedly UUID if your tenant uses UUID for NGN
#   EMBEDLY_PAYOUT_API_KEY=       # optional; defaults to EMBEDLY_API_KEY for payout + webhook HMAC
#   EMBEDLY_PAYOUT_WEBHOOK_URL=https://suqsphere.com/api/wallet/embedly/payout-webhook/
#
# If the server copy is NOT a git clone (no .git on the server), `git pull` will fail.
# After `git push origin master`, sync from your machine, e.g. (preserve server .env):
#   rsync -avz --exclude 'venv/' --exclude '.git/' --exclude '.env' --exclude 'media/' --exclude 'staticfiles/' \
#     -e "ssh -i \$SSH_KEY" ./ ubuntu@suqsphere.com:/home/ubuntu/suqsphere/
# Then SSH in and run: migrate, collectstatic, reload nginx, restart daphne (see script body).

set -e

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

# Defaults; override with env
SSH_HOST="${SSH_HOST:-ubuntu@suqsphere.com}"
SSH_KEY="${SSH_KEY:-}"
REMOTE_APP_DIR="${REMOTE_APP_DIR:-/home/ubuntu/suqsphere}"

# Build SSH command
SSH_CMD="ssh -o ConnectTimeout=15"
if [[ -n "$SSH_KEY" && -f "$SSH_KEY" ]]; then
  SSH_CMD="$SSH_CMD -i $SSH_KEY"
fi
SSH_CMD="$SSH_CMD $SSH_HOST"

echo "--- Checking venv is not tracked by git ---"
if git ls-files | grep -q 'venv/'; then
  echo "ERROR: venv is tracked by git. Remove it from the repo and .gitignore it."
  exit 1
fi
echo "OK: venv not in git"

echo "--- Pushing to origin (no venv) ---"
git status --short
if [[ "$SKIP_PUSH" != "1" ]]; then
  echo "Run: git push origin   (or set SKIP_PUSH=1 to only run remote steps)"
  git push origin
fi

echo "--- Deploying on server: $SSH_HOST ---"
$SSH_CMD "set -e
  cd $REMOTE_APP_DIR
  git pull origin
  source venv/bin/activate
  pip install -r requirements.txt -q
  echo '--- PostgreSQL: applying forward migrations only (migrate --noinput) ---'
  python manage.py migrate --noinput
  python manage.py collectstatic --noinput
  sudo systemctl reload nginx
  sudo systemctl restart daphne
  echo 'Done: nginx reloaded, daphne restarted.'
"

echo "--- Deploy complete ---"
