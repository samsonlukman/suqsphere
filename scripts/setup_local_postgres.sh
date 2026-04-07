#!/usr/bin/env bash
# Create local Postgres role + database to match project4/settings.py DATABASES['default'].
# Requires: psql on PATH, PostgreSQL running (e.g. brew services start postgresql@16).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
SETTINGS="$ROOT/project4/settings.py"

if [[ ! -f "$SETTINGS" ]]; then
  echo "Cannot find $SETTINGS"
  exit 1
fi

parse_db() {
  python3 -c "
import re
t = open('$SETTINGS', encoding='utf-8').read()
i = t.rfind('DATABASES = {')
if i < 0:
    raise SystemExit(1)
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
DB_PASS="${_parsed[2]}"

if [[ -z "$DB_NAME" || -z "$DB_USER" || -z "$DB_PASS" ]]; then
  echo "Could not parse NAME/USER/PASSWORD from settings.py"
  exit 1
fi

echo "Using from settings.py: DB=$DB_NAME USER=$DB_USER"
echo "Creating role (if needed) and database..."

# Password must not contain single quotes for this heredoc; set manually if it does.
psql postgres -v ON_ERROR_STOP=1 <<SQL
DO \$\$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = '$DB_USER') THEN
    CREATE ROLE $DB_USER LOGIN PASSWORD '$DB_PASS';
  ELSE
    ALTER ROLE $DB_USER WITH PASSWORD '$DB_PASS';
  END IF;
END
\$\$;
SQL

EXISTS=$(psql postgres -tAc "SELECT 1 FROM pg_database WHERE datname='$DB_NAME'" || true)
if [[ "$EXISTS" != "1" ]]; then
  psql postgres -v ON_ERROR_STOP=1 -c "CREATE DATABASE \"$DB_NAME\" OWNER $DB_USER;"
else
  echo "Database $DB_NAME already exists (skipping CREATE)."
fi

psql postgres -v ON_ERROR_STOP=1 -c "GRANT ALL PRIVILEGES ON DATABASE \"$DB_NAME\" TO $DB_USER;"

echo "Done. Restore a dump with: scripts/restore_local_db.sh /path/to/dump.sql.gz"
