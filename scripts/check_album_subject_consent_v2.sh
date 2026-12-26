#!/usr/bin/env bash
# Fresh disposable native PG cluster only. No actual Supabase credentials or target.
set -euo pipefail
cd "$(dirname "$0")/.."
bin="$(realpath "${1:?provide PostgreSQL bin directory}")"
for cmd in initdb pg_ctl psql createdb; do test -x "$bin/$cmd"; done
tmp="$(mktemp -d /tmp/sakura-album-consent.XXXXXXXX)"
trap '"$bin/pg_ctl" -D "$tmp/db" -m immediate -w stop >/dev/null 2>&1 || true; rm -rf -- "$tmp"' EXIT
while IFS= read -r name; do [[ "$name" == PG* ]] && unset "$name"; done < <(compgen -e) || true
export PGHOST=127.0.0.1 PGPORT=55442 PGUSER=postgres PGDATABASE=postgres
export PGOPTIONS='-c sakura.isolated_beta_fixture=true'
"$bin/initdb" -D "$tmp/db" -U postgres -A trust -E UTF8 --no-locale >/dev/null
# Normal postmaster before all schema creation ensures normal user OIDs and real RLS.
"$bin/pg_ctl" -D "$tmp/db" -l "$tmp/log" -o "-h 127.0.0.1 -k '' -p $PGPORT" -w start >/dev/null
"$bin/psql" -X -v ON_ERROR_STOP=1 -c 'create role anon nologin;create role authenticated nologin;' >/dev/null
"$bin/createdb" upgraded_restore
export PGDATABASE=upgraded_restore
"$bin/psql" -X -v ON_ERROR_STOP=1 -f tests/fixtures/beta_chat_album_platform_v1.sql >/dev/null
"$bin/psql" -X -v ON_ERROR_STOP=1 -f tests/run_beta_chat_album_v1.sql >/dev/null
"$bin/psql" -X -v ON_ERROR_STOP=1 -f tests/fixtures/beta_album_subject_roster_v2.sql >/dev/null
"$bin/psql" -X -v ON_ERROR_STOP=1 -f drafts/beta_album_subject_consent_v2.sql >/dev/null
"$bin/psql" -X -v ON_ERROR_STOP=1 -f tests/beta_album_subject_consent_v2.sql
if [[ $# -gt 1 ]]; then
  PG_NODE_CLIENT="$(realpath "$2")" node tests/beta_album_subject_consent_race_v2.cjs
fi
