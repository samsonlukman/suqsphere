#!/usr/bin/env bash
# Deploy backend to production: sync network/ (models, API, migrations, templates, commands),
# then migrate, collectstatic, reload nginx, restart daphne.
#
# Usage:
#   SSH_KEY=~/path/to/key.pem ./scripts/deploy-backend-changes.sh
#   SSH_KEY=... SSH_HOST=ubuntu@suqsphere.com REMOTE_APP_DIR=/home/ubuntu/suqsphere ./scripts/deploy-backend-changes.sh
#
# Optional: also push project4 settings/urls (off by default — production may override settings locally):
#   DEPLOY_PROJECT4=1 SSH_KEY=... ./scripts/deploy-backend-changes.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
SSH_HOST="${SSH_HOST:-ubuntu@suqsphere.com}"
SSH_KEY="${SSH_KEY:-}"
REMOTE_APP_DIR="${REMOTE_APP_DIR:-/home/ubuntu/suqsphere}"
DEPLOY_PROJECT4="${DEPLOY_PROJECT4:-0}"

if [[ -z "$SSH_KEY" || ! -f "$SSH_KEY" ]]; then
  if [[ -f "$HOME/Downloads/Tamedo@697.pem" ]]; then
    SSH_KEY="$HOME/Downloads/Tamedo@697.pem"
  else
    echo "Usage: SSH_KEY=/path/to/your.pem $0"
    exit 1
  fi
fi

SSH_BASE=(ssh -i "$SSH_KEY" -o ConnectTimeout=20 -o StrictHostKeyChecking=accept-new)
# No --delete: avoid removing server-only files under network/
RSYNC_E=(rsync -avz --exclude '__pycache__' --exclude '*.pyc' --exclude '.DS_Store' -e "ssh -i $SSH_KEY -o ConnectTimeout=20 -o StrictHostKeyChecking=accept-new")

echo "--- Deploying from $BACKEND_ROOT → $SSH_HOST:$REMOTE_APP_DIR ---"

echo "Syncing network/ ..."
"${RSYNC_E[@]}" "$BACKEND_ROOT/network/" "$SSH_HOST:$REMOTE_APP_DIR/network/"

if [[ "$DEPLOY_PROJECT4" == "1" ]]; then
  echo "Syncing project4/urls.py and project4/settings.py ..."
  scp -i "$SSH_KEY" -o ConnectTimeout=20 -o StrictHostKeyChecking=accept-new \
    "$BACKEND_ROOT/project4/urls.py" "$SSH_HOST:$REMOTE_APP_DIR/project4/urls.py"
  scp -i "$SSH_KEY" -o ConnectTimeout=20 -o StrictHostKeyChecking=accept-new \
    "$BACKEND_ROOT/project4/settings.py" "$SSH_HOST:$REMOTE_APP_DIR/project4/settings.py"
fi

echo "--- migrate · collectstatic · reload services ---"
echo "(PostgreSQL: forward migrations only — migrate --noinput; no flush/reset)"
"${SSH_BASE[@]}" "$SSH_HOST" bash -s <<REMOTE
set -euo pipefail
cd "$REMOTE_APP_DIR"
source venv/bin/activate
python manage.py migrate --noinput
python manage.py collectstatic --noinput
sudo systemctl reload nginx
sudo systemctl restart daphne
echo "Done: migrations applied, static collected, nginx reloaded, daphne restarted."
REMOTE

echo "--- Finished ---"
