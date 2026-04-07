#!/usr/bin/env bash
# Restore a production pg_dump into local DB matching settings.py.
# Usage:
#   scripts/restore_local_db.sh ~/Downloads/suqsphere_dump.sql.gz
#   scripts/restore_local_db.sh ~/Downloads/suqsphere_dump.sql
#   scripts/restore_local_db.sh ~/Downloads/suqsphere.dump   # custom format -> pg_restore
set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <dump.sql | dump.sql.gz | dump.dump>"
  exit 1
fi

DUMP="$1"
if [[ ! -f "$DUMP" ]]; then
  echo "File not found: $DUMP"
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
SETTINGS="$ROOT/project4/settings.py"

parse_db() {
  python3 -c "
import re
t = open('$SETTINGS', encoding='utf-8').read()
i = t.rfind('DATABASES = {')
block = t[i : i + 2500]
for k in ('NAME', 'USER', 'PASSWORD'):
    m = re.search(r\"'\" + k + r\"':\\s*'([^']*)'\", block)
    print(m.group(1) if m else '')
"
}

_parsed=()
while IFS= read -r line; do _parsed+=("$line"); done < <(parse_db)
DB_NAME="${_parsed[0]}"
DB_USER="${_parsed[1]}"
export PGPASSWORD="${_parsed[2]}"

echo "Recreating database $DB_NAME (drops existing local data)..."
psql postgres -v ON_ERROR_STOP=1 -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = '$DB_NAME' AND pid <> pg_backend_pid();" 2>/dev/null || true
psql postgres -v ON_ERROR_STOP=1 -c "DROP DATABASE IF EXISTS \"$DB_NAME\";"
psql postgres -v ON_ERROR_STOP=1 -c "CREATE DATABASE \"$DB_NAME\" OWNER $DB_USER;"
psql postgres -v ON_ERROR_STOP=1 -c "GRANT ALL PRIVILEGES ON DATABASE \"$DB_NAME\" TO $DB_USER;"

echo "Restoring from $DUMP ..."

if [[ "$DUMP" == *.gz ]]; then
  gunzip -c "$DUMP" | psql -h localhost -U "$DB_USER" -d "$DB_NAME" -v ON_ERROR_STOP=1
elif [[ "$DUMP" == *.dump ]] || file "$DUMP" | grep -qi 'PostgreSQL custom database dump'; then
  pg_restore -h localhost -U "$DB_USER" -d "$DB_NAME" --no-owner --no-acl --verbose "$DUMP" || true
  # pg_restore returns 1 if there were warnings; often still OK
else
  psql -h localhost -U "$DB_USER" -d "$DB_NAME" -v ON_ERROR_STOP=1 -f "$DUMP"
fi

unset PGPASSWORD
echo "Done. Run: cd $ROOT && python manage.py runserver"
