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
# Example (EC2): SSH_KEY=~/Downloads/Tamedo@697.pem SSH_HOST=ubuntu@16.16.144.194 ./scripts/deploy-to-production.sh
#
# Production DB (PostgreSQL): this script only runs `migrate --noinput` (forward migrations).
# It does NOT flush, drop, or reset the database. Never run migrate --fake on production unless you intend to.
# To preview SQL first: on the server, run `source venv/bin/activate && python manage.py migrate --plan`
#
# SKIP_PUSH=1  — only run remote pull / migrate / collectstatic / services (no local git push)
# EMBEDLY_API_KEY='BSK-...'  — optional; if set, updates server .env Embedly keys and restarts daphne again.
#   Use --inject-embedly-only to only update .env + restart daphne (no git pull / migrate).
#   Use --inject-payout-source-only to merge EMBEDLY_PAYOUT_SOURCE_ACCOUNT_NUMBER (and optional name) into .env
#   without EMBEDLY_API_KEY. Defaults number to 9710404837 unless EMBEDLY_PAYOUT_SOURCE_ACCOUNT_NUMBER is set.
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

INJECT_ONLY=0
PAYOUT_SRC_INJECT_ONLY=0
if [[ "${1:-}" == "--inject-embedly-only" ]]; then
  INJECT_ONLY=1
  if [[ -z "${EMBEDLY_API_KEY:-}" ]]; then
    echo "ERROR: set EMBEDLY_API_KEY for --inject-embedly-only"
    exit 1
  fi
elif [[ "${1:-}" == "--inject-payout-source-only" ]]; then
  PAYOUT_SRC_INJECT_ONLY=1
fi

if [[ "$INJECT_ONLY" != "1" && "$PAYOUT_SRC_INJECT_ONLY" != "1" ]]; then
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
fi

# Optional: write Embedly keys into server .env (never store in git).
# Full deploy + inject:  SSH_KEY=... EMBEDLY_API_KEY='BSK-...' ./scripts/deploy-to-production.sh
# Inject only:           SSH_KEY=... EMBEDLY_API_KEY='BSK-...' ./scripts/deploy-to-production.sh --inject-embedly-only
if [[ -n "${EMBEDLY_API_KEY:-}" ]]; then
  echo "--- Updating Embedly vars in server .env ---"
  _B64=$(printf '%s' "$EMBEDLY_API_KEY" | base64 | tr -d '\n')
  _INJECT_SRC="${EMBEDLY_PAYOUT_SOURCE_ACCOUNT_NUMBER:-9710404837}"
  _INJECT_SRC=$(printf '%s' "$_INJECT_SRC" | tr -cd '0-9')
  [[ -n "$_INJECT_SRC" ]] || _INJECT_SRC="9710404837"
  $SSH_CMD "python3 -c \"
import base64, pathlib
k = base64.b64decode('$_B64').decode().strip()
p = pathlib.Path('$REMOTE_APP_DIR') / '.env'
lines = p.read_text().splitlines() if p.exists() else []
vals = {
    'EMBEDLY_API_KEY': k,
    'EMBEDLY_ORGANIZATION_ID': '93f93c0f-3b7b-11f1-9999-0214de0002b0',
    'EMBEDLY_PAYOUT_WEBHOOK_URL': 'https://suqsphere.com/api/wallet/embedly/payout-webhook/',
    'EMBEDLY_PAYOUT_SOURCE_ACCOUNT_NUMBER': '$_INJECT_SRC',
}
seen = set()
out = []
for line in lines:
    if '=' not in line or line.lstrip().startswith('#'):
        out.append(line)
        continue
    name = line.split('=', 1)[0].strip()
    if name in vals:
        seen.add(name)
        out.append(name + '=' + vals[name])
    else:
        out.append(line)
for name, val in vals.items():
    if name not in seen:
        out.append(name + '=' + val)
p.write_text(chr(10).join(out) + chr(10))
print('Updated Embedly keys in', p)
\""
  echo "--- Restarting daphne to load new .env ---"
  $SSH_CMD "sudo systemctl restart daphne && echo 'daphne restarted.'"
fi

if [[ "$PAYOUT_SRC_INJECT_ONLY" == "1" ]]; then
  _SRC_NUM="${EMBEDLY_PAYOUT_SOURCE_ACCOUNT_NUMBER:-9710404837}"
  _SRC_NUM=$(printf '%s' "$_SRC_NUM" | tr -cd '0-9')
  [[ -n "$_SRC_NUM" ]] || _SRC_NUM="9710404837"
  echo "--- Updating payout source account in server .env (number only) ---"
  $SSH_CMD "python3 -c \"
import pathlib
p = pathlib.Path('$REMOTE_APP_DIR') / '.env'
lines = p.read_text().splitlines() if p.exists() else []
vals = {'EMBEDLY_PAYOUT_SOURCE_ACCOUNT_NUMBER': '$_SRC_NUM'}
seen = set()
out = []
for line in lines:
    if '=' not in line or line.lstrip().startswith('#'):
        out.append(line)
        continue
    name = line.split('=', 1)[0].strip()
    if name in vals:
        seen.add(name)
        out.append(name + '=' + vals[name])
    else:
        out.append(line)
for name, val in vals.items():
    if name not in seen:
        out.append(name + '=' + val)
p.write_text(chr(10).join(out) + chr(10))
print('Updated payout source in', p)
\""
  echo "--- Restarting daphne ---"
  $SSH_CMD "sudo systemctl restart daphne && echo 'daphne restarted.'"
fi

echo "--- Deploy complete ---"
