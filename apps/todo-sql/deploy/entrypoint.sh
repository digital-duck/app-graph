#!/bin/sh
# Container start: fix the volume's owner, restore the database from the backup when the volume is empty, then run the
# server under Litestream (continuous backup) when a replica is configured, or by itself when it is not.
set -eu
DB="${DATABASE_PATH:-/data/todos.db}"
mkdir -p "$(dirname "$DB")"
chown app "$(dirname "$DB")"

run_as_app() { exec setpriv --reuid=app --regid=app --clear-groups "$@"; }
SERVER="uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080} --proxy-headers --forwarded-allow-ips=*"

if [ -n "${LITESTREAM_REPLICA_URL:-}" ]; then
  # restores only when there is no database yet and a backup exists; a fresh deployment starts empty
  setpriv --reuid=app --regid=app --clear-groups litestream restore -config /etc/litestream.yml -if-db-not-exists -if-replica-exists "$DB"
  run_as_app litestream replicate -config /etc/litestream.yml -exec "$SERVER"
fi
echo "LITESTREAM_REPLICA_URL is not set: running WITHOUT a backup" >&2
run_as_app sh -c "exec $SERVER"
