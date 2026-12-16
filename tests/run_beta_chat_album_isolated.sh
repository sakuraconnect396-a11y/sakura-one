#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if ! command -v initdb >/dev/null; then
 export PATH="$(pg_config --bindir):$PATH"
fi
if [[ $(id -u) == 0 ]]; then echo 'Run as unprivileged user' >&2; exit 2; fi
tmp=$(mktemp -d)
cleanup() { pg_ctl -D "$tmp/db" -m immediate stop >/dev/null 2>&1 || true; rm -rf "$tmp"; }
trap cleanup EXIT
initdb -D "$tmp/db" -A trust >/dev/null
pg_ctl -D "$tmp/db" -l "$tmp/log" -o "-k $tmp -h ''" -w start >/dev/null
export PGHOST="$tmp" PGPORT=5432 PGUSER="$(id -un)" PGDATABASE=postgres
unset PGSERVICE PGSERVICEFILE PGOPTIONS PGHOSTADDR
psql -X -v ON_ERROR_STOP=1 -c 'create role anon nologin; create role authenticated nologin;'
createdb upgraded_restore
export PGDATABASE=upgraded_restore
export PGOPTIONS='-c sakura.isolated_beta_fixture=true'
psql -X -v ON_ERROR_STOP=1 -f tests/fixtures/beta_chat_album_platform_v1.sql
psql -X -v ON_ERROR_STOP=1 -f tests/run_beta_chat_album_v1.sql
psql -X -v ON_ERROR_STOP=1 -f tests/fixtures/beta_chat_album_seed_v1.sql
# Minimal extra roster schema for the scoped API's prerequisites, in the disposable room fixture.
psql -X -v ON_ERROR_STOP=1 -f tests/fixtures/beta_chat_cutover_platform_v1.sql
psql -X -v ON_ERROR_STOP=1 -f drafts/team_polls_052.sql
psql -X -v ON_ERROR_STOP=1 -f drafts/team_messages_052.sql
psql -X -v ON_ERROR_STOP=1 -f drafts/chat_scoped_dispatch_v1.sql
psql -X -v ON_ERROR_STOP=1 -f drafts/chat_legacy_cutover_state_v1.sql
psql -X -v ON_ERROR_STOP=1 -f drafts/chat_team_readonly_v1.sql
psql -X -v ON_ERROR_STOP=1 -f drafts/chat_room_readonly_v1.sql
psql -X -v ON_ERROR_STOP=1 -f tests/beta_chat_room_cutover_v1.sql
echo 'PASS: isolated chat album rehearsal'

# Reuse only the disposable cluster, not the populated album database.
export PGDATABASE=postgres
 dropdb upgraded_restore
 createdb upgraded_restore
export PGDATABASE=upgraded_restore
psql -X -v ON_ERROR_STOP=1 -f tests/health_staff_revocation_v1.sql
echo 'PASS: health staff revocation regression'
