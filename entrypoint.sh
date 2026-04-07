#!/bin/bash
set -e
export DJANGO_SETTINGS_MODULE=project4.settings

# Wait for Postgres
until python -c "
import os
import psycopg2
from project4.settings import DATABASES
db = DATABASES['default']
conn = psycopg2.connect(
    host=db['HOST'],
    port=db.get('PORT', 5432),
    user=db['USER'],
    password=db['PASSWORD'],
    dbname=db['NAME'],
    connect_timeout=3
)
conn.close()
" 2>/dev/null; do
  echo "Waiting for PostgreSQL..."
  sleep 2
done
echo "PostgreSQL is up."

# Only web should migrate/collectstatic (avoids parallel migrate race with Celery)
if [ "${SKIP_DJANGO_SETUP:-0}" != "1" ]; then
  python manage.py migrate --noinput
  python manage.py collectstatic --noinput 2>/dev/null || true
fi

exec "$@"
