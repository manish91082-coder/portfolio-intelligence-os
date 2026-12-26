#!/usr/bin/env bash
set -euo pipefail
# No externally supplied DB URL, no inherited client PG target.
unset PGHOST PGHOSTADDR PGPORT PGUSER PGPASSWORD PGPASSFILE PGSERVICE PGSERVICEFILE PGDATABASE PGOPTIONS
test "$(id -u)" != 0
bindir="$(pg_config --bindir)"
for exe in initdb pg_ctl psql createdb postgres; do test -x "$bindir/$exe"; done
tmp="$(mktemp -d "${RUNNER_TEMP:-/tmp}/p34-role-pg.XXXXXX")"
trap 'if test -f "$tmp/data/postmaster.pid"; then "$bindir/pg_ctl" -D "$tmp/data" -m immediate stop >/dev/null || true; fi; rm -rf -- "$tmp"' EXIT
mkdir "$tmp/socket"; chmod 700 "$tmp/socket"
"$bindir/initdb" -D "$tmp/data" --auth=trust --no-locale --encoding=UTF8 >/dev/null
"$bindir/pg_ctl" -D "$tmp/data" -l "$tmp/server.log" -o "-c listen_addresses='' -c unix_socket_directories='$tmp/socket' -c port=55434 -c max_connections=10" -w start >/dev/null
export PGHOST="$tmp/socket" PGPORT=55434 PGUSER="$(id -un)"
"$bindir/createdb" portfolio
"$bindir/psql" -X -At portfolio -c "SELECT version();"
"$bindir/psql" -X -f disposable-fixture.sql portfolio
"$bindir/psql" -X -f rollback-proposal.sql portfolio
"$bindir/pg_ctl" -D "$tmp/data" -m fast -w stop >/dev/null
echo 'PASS disposable PostgreSQL socket-only role review; no persisted role or database artifact'
