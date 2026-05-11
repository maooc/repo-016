#!/bin/bash
set -e

export DATABASE_URL="${DATABASE_URL:-postgresql+asyncpg://member_user:member_password@127.0.0.1:5432/member_system}"
export DATABASE_SYNC_URL="${DATABASE_SYNC_URL:-postgresql+psycopg2://member_user:member_password@127.0.0.1:5432/member_system}"
export REDIS_URL="${REDIS_URL:-redis://127.0.0.1:6379/0}"
export JWT_SECRET_KEY="${JWT_SECRET_KEY:-your-super-secret-key-change-in-production}"
export JWT_ALGORITHM="${JWT_ALGORITHM:-HS256}"
export JWT_ACCESS_TOKEN_EXPIRE_MINUTES="${JWT_ACCESS_TOKEN_EXPIRE_MINUTES:-60}"

PGDATA="/var/lib/postgresql/data"

if [ ! -f "$PGDATA/PG_VERSION" ]; then
    mkdir -p "$PGDATA"
    chown postgres:postgres "$PGDATA"
    gosu postgres initdb -D "$PGDATA" --auth-local=trust --auth-host=md5 --encoding=UTF8
fi

mkdir -p /var/run/postgresql
chown postgres:postgres /var/run/postgresql

touch /var/lib/postgresql/logfile
chown postgres:postgres /var/lib/postgresql/logfile

gosu postgres pg_ctl -D "$PGDATA" -w -l /var/lib/postgresql/logfile start

until pg_isready -h 127.0.0.1 -p 5432 >/dev/null 2>&1; do
    sleep 1
done

psql -U postgres -c "SELECT 1 FROM pg_roles WHERE rolname = 'member_user'" | grep -q 1 || \
    psql -U postgres -c "CREATE USER member_user WITH PASSWORD 'member_password';"

psql -U postgres -c "SELECT 1 FROM pg_database WHERE datname = 'member_system'" | grep -q 1 || \
    psql -U postgres -c "CREATE DATABASE member_system OWNER member_user;"

redis-server --daemonize yes

cd /app
alembic upgrade head

USER_COUNT=$(psql -U postgres -d member_system -tAc "SELECT COUNT(*) FROM users;" 2>/dev/null || echo "0")
if [ "$USER_COUNT" = "0" ]; then
    python3 -m scripts.seed_data
fi

exec python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000
