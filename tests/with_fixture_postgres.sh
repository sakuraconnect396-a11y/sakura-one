#!/usr/bin/env bash
# GitHub Actions custom step shell for SQL-only fixtures.
# Provision a fresh, Unix-socket-only cluster; never inherit a DB target.
set -euo pipefail
[[ $# == 1 && -f $1 ]] || { echo 'Expected one fixture step script' >&2; exit 2; }
step=$(realpath -- "$1")
pg_bin=/usr/lib/postgresql/16/bin
for cmd in initdb pg_ctl psql pg_dump pg_restore createdb dropdb; do
  test -x "$pg_bin/$cmd" || { printf 'Missing PostgreSQL 16 tool: %s\n' "$cmd" >&2; exit 2; }
done
umask 077
cluster=$(mktemp -d /tmp/sakura-fixture.XXXXXXXX)
cleanup() {
  "$pg_bin/pg_ctl" -D "$cluster/db" -m immediate -w stop >/dev/null 2>&1 || true
  rm -rf -- "$cluster"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
# Remove inherited libpq settings, including service files and passwords.
while IFS= read -r var; do
  if [[ $var == PG* ]]; then unset "$var"; fi
done < <(compgen -e)
export PATH="$pg_bin:$PATH"
export PGHOST="$cluster" PGPORT=5432 PGUSER=postgres PGDATABASE=postgres
export PGSERVICEFILE=/dev/null PGPASSFILE=/dev/null PSQLRC=/dev/null
initdb -D "$cluster/db" -U postgres -A trust -E UTF8 --no-locale >/dev/null
pg_ctl -D "$cluster/db" -o "-h '' -k $cluster -p $PGPORT" -l "$cluster/server.log" -w start >/dev/null
createdb sakura_fixture
export PGDATABASE=sakura_fixture
bash --noprofile --norc -e -o pipefail "$step"
