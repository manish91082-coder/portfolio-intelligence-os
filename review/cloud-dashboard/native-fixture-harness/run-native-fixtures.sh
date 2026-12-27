#!/usr/bin/env bash
set -euo pipefail
# Each exact fixture owns a fresh local PostgreSQL 17.12 cluster. No external DB or network.
: "${P34_PG_BIN:?absolute directory containing initdb, pg_ctl, createdb, psql}"
: "${P34_NATIVE_PG_MODULE:?absolute pinned pg module entry}"
: "${P34_ATTACHMENT_REVIEW_DIR:?absolute reviewed source-only attachment directory}"
: "${P34_INTELLIGENCE_REVIEW_DIR:?absolute reviewed source-only intelligence directory}"
BASE="$(cd -- "$(dirname -- "$0")/.." && pwd)"
READER="$BASE/attachment-reader-review"
INCREMENT="$BASE/increment-reader-transport-v2"
for envname in DATABASE_URL P34_DATABASE_URL PGHOST PGPORT PGUSER PGPASSWORD PGSERVICE PGSERVICEFILE PGDATABASE PGSSLMODE PGOPTIONS PGAPPNAME PGCONNECT_TIMEOUT; do unset "$envname";done
test "$(id -u)" -ne 0 || { echo 'Run as disposable non-root Linux user';exit 1; }
case "$("$P34_PG_BIN/postgres" --version)" in *' 17.12'*) ;; *) echo 'Expected exact PostgreSQL 17.12';exit 1;; esac
ADAPTER="$BASE/native-fixture-harness/native-pg-adapter.mjs"
export P34_NATIVE_USER=postgres P34_NATIVE_PORT=55437
ROOT=''
cleanup(){ if [[ -n "$ROOT" ]];then "$P34_PG_BIN/pg_ctl" -D "$ROOT/data" -m immediate -w stop >/dev/null 2>&1 || true;rm -rf -- "$ROOT";ROOT='';fi; }
trap cleanup EXIT
run_one(){
 local db="$1" script="$2";shift 2
 ROOT=$(mktemp -d /tmp/p34-native-fixture-XXXXXXXX)
 chmod 700 "$ROOT"
 export P34_NATIVE_SOCKET="$ROOT" P34_NATIVE_DATABASE="$db"
 "$P34_PG_BIN/initdb" -D "$ROOT/data" --username="$P34_NATIVE_USER" --auth-local=trust --auth-host=reject --no-locale -E UTF8 >"$ROOT/init.log" 2>&1
 "$P34_PG_BIN/pg_ctl" -D "$ROOT/data" -l "$ROOT/server.log" -o "-c listen_addresses='' -c unix_socket_directories='$ROOT' -c unix_socket_permissions=0700 -p $P34_NATIVE_PORT -c log_statement=none" -w start >/dev/null
 "$P34_PG_BIN/createdb" -h "$ROOT" -p "$P34_NATIVE_PORT" -U "$P34_NATIVE_USER" "$db"
 echo "NATIVE FIXTURE: $db"
 env PGLITE_MODULE="$ADAPTER" P34_PGLITE_MODULE="file://$ADAPTER" "$@" node "$script"
 cleanup
}
run_one p34_fixture_attachments "$P34_ATTACHMENT_REVIEW_DIR/test-local.mjs"
run_one p34_fixture_intelligence "$P34_INTELLIGENCE_REVIEW_DIR/test-synthetic.mjs"
run_one p34_fixture_attachment_reader "$READER/test-attachment-reader.mjs" "ATTACHMENT_SCHEMA=$P34_ATTACHMENT_REVIEW_DIR/schema.review.sql"
run_one p34_fixture_increment_metadata "$INCREMENT/test-v1-metadata.mjs" "V1_SCHEMA=$INCREMENT/increment001-schema.review.sql"
# This is the literal name of a new synthetic fixture DB inside the isolated cluster only.
run_one portfolio "$INCREMENT/test-v2-transport.mjs" "V2_SCHEMA=$INCREMENT/increment002-schema.review.sql"
run_one portfolio "$BASE/registry-overlay-review/test-reader.mjs"
run_one portfolio "$BASE/source-association-review/test-reader.mjs"
run_one portfolio "$BASE/userarchive-metadata-review/test-native.mjs"
run_one portfolio "$BASE/canonical-source-association-review/test-native.mjs"
echo 'EXACT NATIVE PG17.12 NINE SYNTHETIC FIXTURES COMPLETE'
