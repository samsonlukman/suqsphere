#!/usr/bin/env bash
# Deploy only the post deep-link fix (network/views.py) to production.
# Copies the file via SCP and restarts Daphne. No git push/pull.
#
# Usage (required: path to your .pem key):
#   SSH_KEY=/path/to/Tamedo@697.pem ./scripts/deploy-post-deeplink-only.sh
#   SSH_KEY=/path/to/Tamedo@697.pem SSH_HOST=ubuntu@13.48.129.45 ./scripts/deploy-post-deeplink-only.sh

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
SSH_HOST="${SSH_HOST:-ubuntu@13.48.129.45}"
SSH_KEY="${SSH_KEY:-}"
REMOTE_APP_DIR="${REMOTE_APP_DIR:-/home/ubuntu/suqsphere}"

if [[ -z "$SSH_KEY" || ! -f "$SSH_KEY" ]]; then
  echo "Usage: SSH_KEY=/path/to/Tamedo@697.pem $0"
  echo "  SSH_KEY must point to your .pem file."
  exit 1
fi

SCP="scp -i $SSH_KEY -o ConnectTimeout=15 -o StrictHostKeyChecking=accept-new"
SSH="ssh -i $SSH_KEY -o ConnectTimeout=15 $SSH_HOST"

echo "--- Copying network/views.py to $SSH_HOST ---"
$SCP "$REPO_ROOT/network/views.py" "$SSH_HOST:$REMOTE_APP_DIR/network/views.py"

echo "--- Restarting Daphne on server ---"
$SSH "sudo systemctl restart daphne && echo 'Daphne restarted.'"

echo "--- Done. Post deep-link now uses suqsphere://post_content/<id>. ---"
