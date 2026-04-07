# Run PostgreSQL locally with a production snapshot

Django is already configured for PostgreSQL in `project4/settings.py`:

| Key      | Value            |
|----------|------------------|
| `NAME`   | `suqsphere_db`   |
| `USER`   | `suqsphere_user` |
| `PASSWORD` | (see settings) |
| `HOST`   | `localhost`      |
| `PORT`   | `5432`           |

Your local Postgres instance should use **the same database name, user, and password** so you don’t need to change Django settings. (For a different password locally, set `DATABASE_URL` or use a `local_settings.py` override—see Django docs.)

---

## 1. Install PostgreSQL on macOS

**Homebrew (recommended):**

```bash
brew install postgresql@16
brew services start postgresql@16
```

Add CLI to your PATH:

**Apple Silicon (Homebrew under /opt/homebrew):**
```bash
echo 'export PATH="/opt/homebrew/opt/postgresql@16/bin:$PATH"' >> ~/.zshrc && source ~/.zshrc
```

**Intel Macs (Homebrew under /usr/local):**
```bash
echo 'export PATH="/usr/local/opt/postgresql@16/bin:$PATH"' >> ~/.zshrc && source ~/.zshrc
```

Check:

```bash
psql --version
```

---

## 2. Create role and database (match Django settings)

From a shell (replace `YOUR_PASSWORD` with the password from `project4/settings.py` → `DATABASES['default']['PASSWORD']`):

```bash
psql postgres -c "CREATE USER suqsphere_user WITH PASSWORD 'YOUR_PASSWORD';" 2>/dev/null || true
psql postgres -c "ALTER USER suqsphere_user WITH PASSWORD 'YOUR_PASSWORD';"
psql postgres -c "CREATE DATABASE suqsphere_db OWNER suqsphere_user;" 2>/dev/null || true
psql postgres -c "GRANT ALL PRIVILEGES ON DATABASE suqsphere_db TO suqsphere_user;"
```

If `CREATE DATABASE` fails because the DB already exists, drop it first (⚠️ destroys local data):

```bash
psql postgres -c "DROP DATABASE IF EXISTS suqsphere_db;"
psql postgres -c "CREATE DATABASE suqsphere_db OWNER suqsphere_user;"
```

---

## 3. Dump production from the server

SSH into production, then run **one** of these.

**Plain SQL (works everywhere):**

```bash
pg_dump -h localhost -U suqsphere_user -d suqsphere_db --no-owner --no-acl -F p -f /tmp/suqsphere_dump.sql
# compress for download
gzip -f /tmp/suqsphere_dump.sql
```

**Custom format (smaller, use `pg_restore`):**

```bash
pg_dump -h localhost -U suqsphere_user -d suqsphere_db -F c -f /tmp/suqsphere.dump
```

Download to your Mac (from your machine):

```bash
scp -i /path/to/your.pem ubuntu@PRODUCTION_IP:/tmp/suqsphere_dump.sql.gz ~/Downloads/
# or
scp -i /path/to/your.pem ubuntu@PRODUCTION_IP:/tmp/suqsphere.dump ~/Downloads/
```

> Production may use a different DB user on the server (e.g. `postgres`). If `suqsphere_user` can’t dump, use the superuser that owns the DB:
>
> ```bash
> sudo -u postgres pg_dump suqsphere_db --no-owner --no-acl -F p -f /tmp/suqsphere_dump.sql
> ```

---

## 4. Restore into local Postgres

**From `.sql` or `.sql.gz`:**

```bash
# if gzipped
gunzip -c ~/Downloads/suqsphere_dump.sql.gz | psql -h localhost -U suqsphere_user -d suqsphere_db

# if plain .sql
psql -h localhost -U suqsphere_user -d suqsphere_db -f ~/Downloads/suqsphere_dump.sql
```

**From custom-format `.dump`:**

```bash
pg_restore -h localhost -U suqsphere_user -d suqsphere_db --no-owner --no-acl --verbose ~/Downloads/suqsphere.dump
```

If restore errors on “role X does not exist”, the dump may reference server roles. Re-dump with `--no-owner --no-acl` as above, or create missing roles locally, or use `pg_restore --no-owner --role=suqsphere_user`.

---

## 5. Run Django against local DB

```bash
cd /path/to/suqsphere
source venv/bin/activate   # if you use a venv
pip install psycopg2-binary  # if not already installed
python manage.py migrate   # usually not needed if restore is full; safe to run
python manage.py runserver
```

Set `DEBUG = True` locally if you want the dev error pages (don’t commit that to production).

---

## 6. Staying independent of AWS

- Keep a recent `pg_dump` on your machine (and optionally encrypted backup storage).
- Re-run dump + restore when you need fresher data.
- Media files are **not** in Postgres; they live under `MEDIA_ROOT` on the server. For full offline parity, rsync `media/` separately if needed.

---

## Helper scripts

See `scripts/setup_local_postgres.sh` and `scripts/restore_local_db.sh` in this repo (optional wrappers around the commands above).
