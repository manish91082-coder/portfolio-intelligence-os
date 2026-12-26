#!/usr/bin/env bash
set -euo pipefail
: "${P34_PG_BIN:?absolute local PG17.12 binaries}"
: "${P34_NATIVE_PG_MODULE:?absolute pinned node-postgres entry}"
unset DATABASE_URL P34_DATABASE_URL PGHOST PGPORT PGUSER PGPASSWORD PGSERVICE PGSERVICEFILE PGDATABASE PGSSLMODE PGOPTIONS PGAPPNAME PGCONNECT_TIMEOUT
test "$(id -u)" -ne 0
case "$("$P34_PG_BIN/postgres" --version)" in *' 17.12'*) ;; *) echo 'Expected exact PostgreSQL 17.12';exit 1;; esac
ROOT=$(mktemp -d /tmp/p34-v3-native-XXXXXXXX)
chmod 700 "$ROOT"
export P34_NATIVE_SOCKET="$ROOT" P34_NATIVE_USER=p34_fixture_owner P34_NATIVE_PORT=55439
cleanup(){ "$P34_PG_BIN/pg_ctl" -D "$ROOT/data" -m immediate -w stop >/dev/null 2>&1 || true;rm -rf -- "$ROOT"; }
trap cleanup EXIT
"$P34_PG_BIN/initdb" -D "$ROOT/data" --username="$P34_NATIVE_USER" --auth-local=trust --auth-host=reject --no-locale -E UTF8 >"$ROOT/init.log" 2>&1
"$P34_PG_BIN/pg_ctl" -D "$ROOT/data" -l "$ROOT/server.log" -o "-c listen_addresses='' -c unix_socket_directories='$ROOT' -c unix_socket_permissions=0700 -p $P34_NATIVE_PORT -c log_statement=none" -w start >/dev/null
for DB in p34_fixture_capture_v3 p34_fixture_capture_v3_race; do "$P34_PG_BIN/createdb" -h "$ROOT" -p "$P34_NATIVE_PORT" -U "$P34_NATIVE_USER" "$DB";done
HERE="$(cd -- "$(dirname -- "$0")";pwd)"
export P34_NATIVE_DATABASE=p34_fixture_capture_v3
node "$HERE/test-native.mjs"
export P34_NATIVE_DATABASE=p34_fixture_capture_v3_race
node "$HERE/test-native-race.mjs"
echo 'EXACT NATIVE PG17.12 V3 SYNTHETIC FIXTURE + CONCURRENCY COMPLETE'
