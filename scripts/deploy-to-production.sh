#!/usr/bin/env bash
# Deploy backend to production EC2.
# - Ensures venv is not in git (already in .gitignore).
# - On server: pull, migrate, collectstatic, reload nginx, restart daphne.
#
# Usage:
#   From repo root (suqproject/):  ./suqsphere/scripts/deploy-to-production.sh
#   Or with explicit SSH:          SSH_HOST=ubuntu@suqsphere.com ./suqsphere/scripts/deploy-to-production.sh
#   Or with key:                   SSH_KEY=/path/to/your.pem SSH_HOST=ubuntu@suqsphere.com ./suqsphere/scripts/deploy-to-production.sh

set -e

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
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
  python manage.py migrate --noinput
  python manage.py collectstatic --noinput
  sudo systemctl reload nginx
  sudo systemctl restart daphne
  echo 'Done: nginx reloaded, daphne restarted.'
"

echo "--- Deploy complete ---"
