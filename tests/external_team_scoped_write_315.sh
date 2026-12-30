#!/usr/bin/env bash
# Native isolated concurrency, PG16 compatibility on CI / PG17 release rehearsal.
set -euo pipefail
cd "$(dirname "$0")/.."
d=$(mktemp -d /tmp/sakura-scope-315-XXXXXX)
unset PGHOSTADDR PGSERVICE PGSERVICEFILE PGOPTIONS PGPASSWORD PGPASSFILE PGDATABASE PGHOST PGUSER PGPORT
export PGHOST="$d" PGPORT=55582 PGUSER=postgres PGDATABASE=postgres PGPASSFILE="$d/no-password" PSQLRC=/dev/null
initdb -U postgres -D "$d/db" -A trust --no-locale -E UTF8 >/dev/null
pg_ctl -D "$d/db" -l "$d/server.log" -o "-h '' -k $d -p $PGPORT" -w start >/dev/null
trap 'pg_ctl -D "$d/db" -m fast -w stop >/dev/null' EXIT
sql() { psql -XAtq -v ON_ERROR_STOP=1 -v VERBOSITY=verbose "$@"; }
must() { [[ "$(sql -c "$1")" == "$2" ]] || { echo "Assertion failed: $1" >&2; exit 1; }; }
wait_event() {
 local app="$1" predicate="$2"
 for i in $(seq 1 100); do
  if [[ "$(sql -c "select count(*) from pg_stat_activity where application_name='$app' and $predicate")" == 1 ]]; then return 0; fi
  sleep .05
 done
 echo "Did not observe expected concurrent state: $app" >&2; exit 1
}
uid() { printf "%s" "$(printf '00000000-0000-4000-8000-%012d' "$1")"; }
q() { printf "'%s'" "$(uid "$1")"; }
ns=sakura_external_provision_315
for f in tests/external_team_315_fixture.sql tests/external_team_coaches_315_fixture.sql tests/external_team_location_coaches_315_fixture.sql tests/external_team_scoped_schedule_315_fixture.sql tests/external_team_scoped_write_315_fixture.sql; do sql -f "$f"; done
for f in drafts/external_team_provision_315_review.sql drafts/external_team_coaches_315_review.sql drafts/external_team_location_coaches_315_review.sql drafts/external_team_scoped_schedule_315_review.sql drafts/external_team_scoped_write_315_review.sql; do PGOPTIONS='-c sakura.isolated_external_team_test=yes' sql -f "$f"; done
sql -c "select $ns.provision($(q 401),$(q 402),$(q 101),'架空'); insert into team_locations values($(q 410),$(q 402),'A',true); insert into athletes(id,team_id,name,status) values($(q 501),$(q 402),'架空選手','active'); insert into athlete_locations values($(q 402),$(q 501),$(q 410)); insert into team_events(id,team_id,title,event_type,event_date,calendar_location_id) values($(q 701),$(q 402),'練習','practice',current_date+7,$(q 410)); insert into event_attendance(team_id,event_id,athlete_id,status,updated_at) values($(q 402),$(q 701),$(q 501),'attending','2026-12-20Z');"
for n in 301 302 303; do sql -c "select $ns.assign_location_coach($(q "$((n+300))"),$(q 402),$(q 101),$(q "$n"),array[$(q 410)]::uuid[])"; done
actor() {
 printf "set role authenticated; set request.jwt.claim.sub='%s'; set request.jwt.claims='{\"session_id\":\"%s\",\"is_anonymous\":false}'; " "$(uid "$1")" "$(uid "$1")"
}
call="select public.external_location_set_response_315($(q 402),$(q 701),$(q 501),'2026-12-20Z','attending',null,'absent','欠席')"
PGAPPNAME=first_scope sql -c "begin; $(actor 301) $call; select pg_sleep(4); commit" >"$d/first" 2>&1 & first=$!
wait_event first_scope "wait_event='PgSleep'"
PGAPPNAME=second_scope sql -c "$(actor 302) $call" >"$d/second" 2>&1 & second=$!
wait_event second_scope "wait_event_type='Lock'"
wait "$first"
if wait "$second"; then echo "Concurrent stale write succeeded" >&2; exit 1; fi
grep -F 'PT409' "$d/second"
must "select status from event_attendance where event_id=$(q 701)" absent
must 'select count(*) from private.attendance_history_v1' 1
must 'select count(*) from notifications' 1
must 'select actor_id from private.attendance_history_v1' "$(uid 301)"
must 'select user_id from notifications' "$(uid 101)"
# Revocation commits while the scoped writer is waiting for the locked receipt.
current=$(sql -c "select updated_at::text from event_attendance where event_id=$(q 701)")
reopen="select public.external_location_set_response_315($(q 402),$(q 701),$(q 501),'$current','absent','欠席','attending',null)"
PGAPPNAME=scope_revoke sql -c "begin; select $ns.revoke_coach($(q 603),$(q 402),$(q 101),$(q 303)); select pg_sleep(4); commit" >"$d/revoke" 2>&1 & revoke=$!
wait_event scope_revoke "wait_event='PgSleep'"
PGAPPNAME=scope_wait sql -c "$(actor 303) $reopen" >"$d/wait" 2>&1 & writer=$!
wait_event scope_wait "wait_event_type='Lock'"
wait "$revoke"
if wait "$writer"; then echo "Revoked writer succeeded" >&2; exit 1; fi
grep -F '42501' "$d/wait"
must "select status from event_attendance where event_id=$(q 701)" absent
must 'select count(*) from private.attendance_history_v1' 1
must 'select count(*) from notifications' 1
echo 'PASS native scoped write: observed lock wait, stale write and revocation rejected, one audit and notice'
