#!/usr/bin/env bash
# Deploy backend to production: sync network/, ileyaorders/, project4/urls.py,
# then migrate, collectstatic, reload nginx, restart daphne.
#
# Usage:
#   SSH_KEY=~/path/to/key.pem ./scripts/deploy-backend-changes.sh
#   SSH_KEY=... SSH_HOST=ubuntu@suqsphere.com REMOTE_APP_DIR=/home/ubuntu/suqsphere ./scripts/deploy-backend-changes.sh
#
# Optional: also push project4/settings.py + celery.py (Celery beat / community tasks):
#   DEPLOY_PROJECT4=1 SSH_KEY=... ./scripts/deploy-backend-changes.sh
#
# DEPLOY_PROJECT4=1 also restarts Celery (community automation is fully automatic via Beat).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
SSH_HOST="${SSH_HOST:-ubuntu@suqsphere.com}"
SSH_KEY="${SSH_KEY:-}"
REMOTE_APP_DIR="${REMOTE_APP_DIR:-/home/ubuntu/suqsphere}"
DEPLOY_PROJECT4="${DEPLOY_PROJECT4:-0}"
COMMUNITY_SETUP="${COMMUNITY_SETUP:-0}"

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

echo "Syncing ileyaorders/ (landing, Lagos rams, ileya26-dev, waitlist API models) ..."
"${RSYNC_E[@]}" "$BACKEND_ROOT/ileyaorders/" "$SSH_HOST:$REMOTE_APP_DIR/ileyaorders/"

echo "Syncing project4/urls.py (root paths: ileya-order, lagos-rams-location, ileya26-dev, …) ..."
scp -i "$SSH_KEY" -o ConnectTimeout=20 -o StrictHostKeyChecking=accept-new \
  "$BACKEND_ROOT/project4/urls.py" "$SSH_HOST:$REMOTE_APP_DIR/project4/urls.py"

if [[ -d "$BACKEND_ROOT/platform-web/dist" ]]; then
  echo "Syncing project4/settings.py (PLATFORM_WEB_FRONTEND_DIST) ..."
  scp -i "$SSH_KEY" -o ConnectTimeout=20 -o StrictHostKeyChecking=accept-new \
    "$BACKEND_ROOT/project4/settings.py" "$SSH_HOST:$REMOTE_APP_DIR/project4/settings.py"
fi

if [[ "$DEPLOY_PROJECT4" == "1" ]]; then
  echo "Syncing project4/settings.py and project4/celery.py ..."
  scp -i "$SSH_KEY" -o ConnectTimeout=20 -o StrictHostKeyChecking=accept-new \
    "$BACKEND_ROOT/project4/settings.py" "$SSH_HOST:$REMOTE_APP_DIR/project4/settings.py"
  scp -i "$SSH_KEY" -o ConnectTimeout=20 -o StrictHostKeyChecking=accept-new \
    "$BACKEND_ROOT/project4/celery.py" "$SSH_HOST:$REMOTE_APP_DIR/project4/celery.py"
fi

if [[ -d "$BACKEND_ROOT/handy-pros-africa/dist" ]]; then
  echo "Syncing handy-pros-africa/dist/ (full hire SPA at /artisan/) ..."
  "${SSH_BASE[@]}" "$SSH_HOST" "mkdir -p $REMOTE_APP_DIR/handy-pros-africa/dist"
  "${RSYNC_E[@]}" "$BACKEND_ROOT/handy-pros-africa/dist/" "$SSH_HOST:$REMOTE_APP_DIR/handy-pros-africa/dist/"
elif [[ -d "$BACKEND_ROOT/artisan-web/dist" ]]; then
  echo "Syncing artisan-web/dist/ (legacy SPA at /artisan/) ..."
  "${SSH_BASE[@]}" "$SSH_HOST" "mkdir -p $REMOTE_APP_DIR/artisan-web/dist"
  "${RSYNC_E[@]}" "$BACKEND_ROOT/artisan-web/dist/" "$SSH_HOST:$REMOTE_APP_DIR/artisan-web/dist/"
fi

if [[ -d "$BACKEND_ROOT/platform-web/dist" ]]; then
  echo "Syncing platform-web/dist/ (social + market + gigs SPA at /app/) ..."
  "${SSH_BASE[@]}" "$SSH_HOST" "mkdir -p $REMOTE_APP_DIR/platform-web/dist"
  "${RSYNC_E[@]}" "$BACKEND_ROOT/platform-web/dist/" "$SSH_HOST:$REMOTE_APP_DIR/platform-web/dist/"
fi

echo "--- migrate · collectstatic · reload services ---"
echo "(PostgreSQL: forward migrations only — migrate --noinput; no flush/reset)"
"${SSH_BASE[@]}" "$SSH_HOST" bash -s <<REMOTE
set -euo pipefail
cd "$REMOTE_APP_DIR"
source venv/bin/activate
python manage.py migrate --noinput
python manage.py seed_artisan_skills 2>/dev/null || true
python manage.py collectstatic --noinput
sudo systemctl reload nginx
sudo systemctl restart daphne
if [[ "$DEPLOY_PROJECT4" == "1" ]]; then
  python manage.py clear_celery_queues --purge --yes || true
  sudo systemctl restart celery-worker celery-beat 2>/dev/null \
    || sudo systemctl restart celery-worker.service celery-beat.service
  echo "Celery restarted (community bot beat tasks disabled unless COMMUNITY_AUTOMATION_ENABLED=1)."
fi
echo "Done: migrations applied, static collected, nginx reloaded, daphne restarted."
REMOTE

echo "--- Finished ---"
