#!/usr/bin/env bash
set -euo pipefail
# Run with explicit locally installed PG17.12 binaries + pinned node-postgres entry. No network, no external creds.
: "${P34_PG_BIN:?absolute directory containing initdb, pg_ctl, createdb, psql}"
: "${P34_NATIVE_PG_MODULE:?absolute pinned pg module entry}"
: "${P34_ATTACHMENT_REVIEW_DIR:?absolute reviewed source-only attachment directory}"
: "${P34_INTELLIGENCE_REVIEW_DIR:?absolute reviewed source-only intelligence directory}"
unset DATABASE_URL P34_DATABASE_URL PGHOST PGPORT PGUSER PGPASSWORD PGSERVICE PGSERVICEFILE PGDATABASE PGSSLMODE PGOPTIONS PGAPPNAME PGCONNECT_TIMEOUT
test "$(id -u)" -ne 0 || { echo 'Run as disposable non-root Linux user';exit 1; }
case "$("$P34_PG_BIN/postgres" --version)" in *' 17.12'*) ;; *) echo 'Expected exact PostgreSQL 17.12';exit 1;; esac
ROOT=$(mktemp -d /tmp/p34-native-fixture-XXXXXXXX)
chmod 700 "$ROOT"
export P34_NATIVE_SOCKET="$ROOT" P34_NATIVE_USER=p34_fixture_owner P34_NATIVE_PORT=55437
cleanup(){ "$P34_PG_BIN/pg_ctl" -D "$ROOT/data" -m immediate -w stop >/dev/null 2>&1 || true;rm -rf -- "$ROOT"; }
trap cleanup EXIT
"$P34_PG_BIN/initdb" -D "$ROOT/data" --username="$P34_NATIVE_USER" --auth-local=trust --auth-host=reject --no-locale -E UTF8 >"$ROOT/init.log" 2>&1
"$P34_PG_BIN/pg_ctl" -D "$ROOT/data" -l "$ROOT/server.log" -o "-c listen_addresses='' -c unix_socket_directories='$ROOT' -c unix_socket_permissions=0700 -p $P34_NATIVE_PORT -c log_statement=none" -w start >/dev/null
for DB in p34_fixture_attachments p34_fixture_intelligence; do
 "$P34_PG_BIN/createdb" -h "$ROOT" -p "$P34_NATIVE_PORT" -U "$P34_NATIVE_USER" "$DB"
done
ADAPTER="$(cd -- "$(dirname -- "$0")"; pwd)/native-pg-adapter.mjs"
export P34_NATIVE_DATABASE=p34_fixture_attachments
PGLITE_MODULE="$ADAPTER" node "$P34_ATTACHMENT_REVIEW_DIR/test-local.mjs"
export P34_NATIVE_DATABASE=p34_fixture_intelligence
P34_PGLITE_MODULE="file://$ADAPTER" node "$P34_INTELLIGENCE_REVIEW_DIR/test-synthetic.mjs"
echo 'EXACT NATIVE PG17.12 SYNTHETIC ATTACHMENT AND INTELLIGENCE FIXTURES COMPLETE'
