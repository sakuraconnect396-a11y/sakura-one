#!/usr/bin/env bash
# PG17. All data artificial. No live connection; fresh Unix-socket cluster.
set -euo pipefail
cd "$(dirname "$0")/.."
d=$(mktemp -d /tmp/sakura-external-315-XXXXXX)
unset PGHOSTADDR PGSERVICE PGSERVICEFILE PGOPTIONS PGPASSWORD PGPASSFILE PGDATABASE PGHOST PGUSER PGPORT
export PGHOST="$d" PGPORT=55581 PGUSER=postgres PGDATABASE=postgres PGPASSFILE="$d/no-password" PSQLRC=/dev/null
initdb -U postgres -D "$d/db" -A trust --no-locale -E UTF8 >/dev/null
pg_ctl -D "$d/db" -l "$d/server.log" -o "-h '' -k $d -p $PGPORT" -w start >/dev/null
trap 'pg_ctl -D "$d/db" -m fast -w stop >/dev/null' EXIT
sql() { psql -XAtq -v ON_ERROR_STOP=1 -v VERBOSITY=verbose "$@"; }
must() { if [[ "$(sql -c "$1")" != "$2" ]]; then echo "Assertion failed: $1" >&2; exit 1; fi; }
reject() {
 if sql -c "$1" >"$d/error" 2>&1; then echo "Unexpected success: $1"; exit 1; fi
 if ! grep -Fq "$2" "$d/error"; then cat "$d/error"; exit 1; fi
}
uid() { printf "'00000000-0000-4000-8000-%012d'" "$1"; }
call() { printf "select sakura_external_provision_315.provision(%s,%s,%s,%s)" "$(uid "$1")" "$(uid "$2")" "$(uid "$3")" "$4"; }
as() { printf "set role authenticated; set request.jwt.claim.sub=%s; %s" "$(uid "$1")" "$2"; }
sql -f tests/external_team_315_fixture.sql
if sql -f drafts/external_team_provision_315_review.sql >"$d/error" 2>&1; then echo 'gate missing'; exit 1; fi
grep -F 'Isolated external-team review only' "$d/error"
must "select to_regnamespace('sakura_external_provision_315') is null" t
# Guard rejects old production shape even in test.
sql -c "create function public.create_team(text) returns uuid language sql as 'select null::uuid'"
if PGOPTIONS='-c sakura.isolated_external_team_test=yes' sql -f drafts/external_team_provision_315_review.sql >"$d/error" 2>&1; then echo 'legacy gate missing'; exit 1; fi
grep -F 'unexpected legacy create_team' "$d/error"
sql -c 'drop function public.create_team(text)'
PGOPTIONS='-c sakura.isolated_external_team_test=yes' sql -f drafts/external_team_provision_315_review.sql
for role in anon authenticated service_role; do
 must "select has_schema_privilege('$role','sakura_external_provision_315','USAGE') or has_function_privilege('$role','sakura_external_provision_315.provision(uuid,uuid,uuid,text)','EXECUTE') or has_table_privilege('$role','sakura_external_provision_315.receipts','SELECT')" f
 reject "set role $role; $(call 11 12 1 "'架空短距離'")" 42501
done
for who in 1 2 7 8; do
 reject "$(as "$who" "$(call 11 12 1 "'架空短距離'")")" 42501
 reject "$(as "$who" "insert into team_members(team_id,user_id,role) values($(uid 10),$(uid "$who"),'coach')")" 42501
done
for who in 3 4 5 6 99; do reject "$(call 11 12 "$who" "'架空短距離'")" 'Verified active account required'; done
reject "$(call 11 12 1 "''")" 'Invalid provisioning request'
reject "$(call 11 12 1 "repeat('X',101)")" 'Invalid provisioning request'
reject "$(call 11 12 1 "E'bad\nname'")" 'Invalid provisioning request'
reject "$(call 11 10 1 "'既存乗っ取り'")" 'Team identifier already exists'
must 'select count(*) from teams' 1
must 'select count(*) from team_members' 3
must 'select count(*) from sakura_external_provision_315.receipts' 0
echo 'PASS gate/operator/verified account/invalid request/old team refusal'

expected='00000000-0000-4000-8000-000000000012'
must "$(call 11 12 1 "'  架空短距離  '")" "$expected"
must "$(call 11 12 1 "'架空短距離'")" "$expected"
must "select name||':'||record_approval_required||':'||direct_chat_enabled||':'||album_member_upload_enabled from teams where id=$(uid 12)" '架空短距離:true:false:false'
must "select team_kind||':'||show_fees||':'||show_guardians||':'||('weight'=any(morning_fields)) from training_team_settings where team_id=$(uid 12)" 'club:true:true:false'
must "select count(*) from team_members where team_id=$(uid 12) and user_id=$(uid 1) and role='coach'" 1
must "select count(*) from team_members where team_id=$(uid 10)" 3
must "$(as 1 "select name from teams")" '架空短距離'
for who in 2 7 8; do must "$(as "$who" "select name from teams")" '既存の架空チーム'; done
must "$(as 1 "select is_team_coach($(uid 12)) and not is_team_coach($(uid 10))")" t
must "$(as 2 "select is_team_coach($(uid 10)) and not is_team_coach($(uid 12))")" t
must "$(as 2 "select count(*) from training_team_settings where team_id=$(uid 12)")" 0
reject "$(as 2 "insert into training_team_settings(team_id) values($(uid 12))")" 42501
reject "$(call 11 13 1 "'架空短距離'")" 'Provisioning request differs'
reject "$(call 11 12 2 "'架空短距離'")" 'Provisioning request differs'
reject "$(call 11 12 1 "'変更'")" 'Provisioning request differs'
reject "$(call 14 12 1 "'架空短距離'")" 'Team identifier already exists'
must 'select count(*) from teams' 2
must 'select count(*) from sakura_external_provision_315.receipts' 1
echo 'PASS atomic defaults, cross-team isolation, receipt replay/conflicts'

# Force failure at the last write: nothing before it may persist.
sql -c "alter table sakura_external_provision_315.receipts add constraint fixture_fail check(request_id <> $(uid 21))"
reject "$(call 21 22 2 "'失敗用'")" 23514
must "select count(*) from teams where id=$(uid 22)" 0
must "select count(*) from team_members where team_id=$(uid 22)" 0
must "select count(*) from training_team_settings where team_id=$(uid 22)" 0
sql -c "alter table sakura_external_provision_315.receipts drop constraint fixture_fail"
# Races with same request: one write, second receives exactly the same UUID.
v=$(call 31 32 2 "'同時作成'")
sql -c "begin; $v; select pg_sleep(1); commit;" >"$d/first" & a=$!
sleep .2
sql -c "$v" >"$d/second" & b=$!
wait "$a"; wait "$b"
grep -qx '00000000-0000-4000-8000-000000000032' "$d/first"
grep -qx '00000000-0000-4000-8000-000000000032' "$d/second"
must "select count(*) from teams where id=$(uid 32)" 1
must "select count(*) from team_members where team_id=$(uid 32)" 1
must "select count(*) from sakura_external_provision_315.receipts where team_id=$(uid 32)" 1
# Distinct request same team UUID: loser must not adopt the winner's team.
v=$(call 41 42 1 "'別要求競合'")
sql -c "begin; $v; select pg_sleep(1); commit;" >"$d/first" & a=$!
sleep .2
if sql -c "$(call 43 42 2 "'別要求競合'")" >"$d/second" 2>&1; then echo 'conflicting request succeeded'; exit 1; fi
wait "$a"
grep -E '23505|PT409' "$d/second"
must "select count(*) from team_members where team_id=$(uid 42) and user_id=$(uid 2)" 0
must "select count(*) from sakura_external_provision_315.receipts where team_id=$(uid 42)" 1

# Revocation and rename are never silently repaired on replay.
sql -c "delete from team_members where team_id=$(uid 12) and user_id=$(uid 1)"
reject "$(call 11 12 1 "'架空短距離'")" 'Manager no longer matches receipt'
must "$(as 1 "select count(*) from teams where id=$(uid 12)")" 0
must "select count(*) from team_members where team_id=$(uid 12)" 0
sql -c "update teams set name='改名' where id=$(uid 32)"
reject "$(call 31 32 2 "'同時作成'")" 'Team no longer matches receipt'
must "select name from teams where id=$(uid 32)" 改名
echo 'PASS rollback, concurrent retries, collisions, revocation and rename'
echo 'PASS external-team 315 native isolated review, no live services'
