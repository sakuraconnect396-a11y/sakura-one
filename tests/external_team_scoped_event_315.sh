#!/usr/bin/env bash
# Native isolated concurrency, PG16 compatibility on CI / PG17 release rehearsal.
set -euo pipefail
cd "$(dirname "$0")/.."
d=$(mktemp -d /tmp/sakura-event-315-XXXXXX)
unset PGHOSTADDR PGSERVICE PGSERVICEFILE PGOPTIONS PGPASSWORD PGPASSFILE PGDATABASE PGHOST PGUSER PGPORT
export PGHOST="$d" PGPORT=55583 PGUSER=postgres PGDATABASE=postgres PGPASSFILE="$d/no-password" PSQLRC=/dev/null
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
for f in tests/external_team_315_fixture.sql tests/external_team_coaches_315_fixture.sql tests/external_team_location_coaches_315_fixture.sql tests/external_team_scoped_schedule_315_fixture.sql tests/external_team_scoped_write_315_fixture.sql tests/external_team_scoped_event_315_fixture.sql tests/external_team_scoped_menu_315_fixture.sql tests/external_team_scoped_makeup_315_fixture.sql; do sql -f "$f"; done
for f in drafts/external_team_provision_315_review.sql drafts/external_team_coaches_315_review.sql drafts/external_team_location_coaches_315_review.sql drafts/external_team_scoped_schedule_315_review.sql drafts/external_team_scoped_write_315_review.sql drafts/external_team_scoped_event_315_review.sql drafts/external_team_scope_change_315_review.sql drafts/external_team_scoped_menu_315_review.sql drafts/external_team_scoped_makeup_315_review.sql drafts/external_team_scoped_event_edit_315_review.sql drafts/external_team_coach_invites_315_review.sql; do PGOPTIONS='-c sakura.isolated_external_team_test=yes' sql -f "$f"; done
day="((now() at time zone 'Asia/Tokyo')::date+7)"
bit="(1<<extract(dow from $day)::int)"
sql -c "select $ns.provision($(q 401),$(q 402),$(q 101),'架空'); insert into team_locations values($(q 410),$(q 402),'A',true,$bit); insert into athletes(id,team_id,name,status,user_id) values($(q 501),$(q 402),'架空選手','active',$(q 103)); insert into athlete_locations values($(q 402),$(q 501),$(q 410)); insert into practice_week_090 values($(q 402),$(q 501),$bit); insert into team_members(team_id,user_id,role) values($(q 402),$(q 103),'athlete'),($(q 402),$(q 106),'parent'); insert into parent_links values($(q 402),$(q 501),$(q 106));"
for n in 301 302 303; do sql -c "select $ns.assign_location_coach($(q "$((n+300))"),$(q 402),$(q 101),$(q "$n"),array[$(q 410)]::uuid[])"; done
actor() {
 printf "set role authenticated; set request.jwt.claim.sub='%s'; set request.jwt.claims='{\"session_id\":\"%s\",\"is_anonymous\":false}'; " "$(uid "$1")" "$(uid "$1")"
}

create() {
 printf "select public.external_location_create_practice_315(%s,%s,%s,%s,%s,'%s','09:00','10:30','集合')" "$(q "$1")" "$(q "$2")" "$(q 402)" "$(q 410)" "$day" "$3"
}
check_one() {
 must "select count(*) from $ns.event_receipts" 1
 must "select count(*) from $ns.event_targets" 1
 must "select count(*) from team_events" 1
 must "select count(*) from event_attendance where event_id=$(q 701)" 1
 must "select count(*) from notifications where reference_id=$(q 701)" 3
 must "select count(*) from notifications where reference_id=$(q 701) and user_id not in ($(q 101),$(q 103),$(q 106))" 0
}
# Same actor, same request: the second transaction waits for the first.
call=$(create 801 701 '短距離練習')
PGAPPNAME=event_first sql -c "begin; $(actor 301) $call; select pg_sleep(4); commit" >"$d/first" 2>&1 & first=$!
wait_event event_first "wait_event='PgSleep'"
PGAPPNAME=event_retry sql -c "$(actor 301) $call" >"$d/retry" 2>&1 & retry=$!
wait_event event_retry "wait_event_type='Lock'"
# A second coach with another request cannot create the same occurrence.
PGAPPNAME=event_duplicate sql -c "$(actor 302) $(create 802 702 '短距離練習')" >"$d/duplicate" 2>&1 & duplicate=$!
wait_event event_duplicate "wait_event_type='Lock'"
wait "$first"
wait "$retry"
grep -Fx "$(uid 701)" "$d/retry"
if wait "$duplicate"; then echo 'Concurrent duplicate event succeeded' >&2; exit 1; fi
grep -F '23505' "$d/duplicate"
check_one
# Losing permissions before the lock is acquired cannot create a new event.
PGAPPNAME=event_revoke sql -c "begin; select $ns.revoke_coach($(q 603),$(q 402),$(q 101),$(q 303)); select pg_sleep(4); commit" >"$d/revoke" 2>&1 & revoke=$!
wait_event event_revoke "wait_event='PgSleep'"
PGAPPNAME=event_revoked sql -c "$(actor 303) $(create 803 703 '別練習')" >"$d/revoked" 2>&1 & writer=$!
wait_event event_revoked "wait_event_type='Lock'"
wait "$revoke"
if wait "$writer"; then echo 'Revoked creator succeeded' >&2; exit 1; fi
grep -F '42501' "$d/revoked"
check_one
echo 'PASS native scoped event: concurrent replay, duplicate and revoked creation; single event/roster and three notices'

# Menu publish uses one transaction and a team-level advisory lock, so two
# scoped coaches cannot send the same selected menu twice.
menu() {
 printf "select public.external_location_publish_menu_315(%s,%s,%s,%s,%s,'%s','休憩',array[%s]::uuid[])" "$(q "$1")" "$(q "$2")" "$(q 402)" "$(q 410)" "$day" "$3" "$(q 501)"
}
call=$(menu 901 751 '60m×5')
PGAPPNAME=menu_first sql -c "begin; $(actor 301) $call; select pg_sleep(4); commit" >"$d/menu-first" 2>&1 & first=$!
wait_event menu_first "wait_event='PgSleep'"
PGAPPNAME=menu_retry sql -c "$(actor 301) $call" >"$d/menu-retry" 2>&1 & retry=$!
wait_event menu_retry "wait_event_type='Lock'"
PGAPPNAME=menu_duplicate sql -c "$(actor 302) $(menu 902 752 '60m×5')" >"$d/menu-duplicate" 2>&1 & duplicate=$!
wait_event menu_duplicate "wait_event_type='Lock'"
wait "$first"
wait "$retry"
grep -Fx "$(uid 751)" "$d/menu-retry"
if wait "$duplicate"; then echo 'Concurrent duplicate menu succeeded' >&2; exit 1; fi
grep -F '23505' "$d/menu-duplicate"
must "select count(*) from $ns.menu_receipts" 1
must "select count(*) from training_menus where not draft" 1
must "select count(*) from training_targets" 1
must "select count(*) from notifications where reference_id=$(q 751)" 2
must "select count(*) from notifications where reference_id=$(q 751) and user_id not in ($(q 103),$(q 106))" 0
sql -c "select $ns.assign_location_coach($(q 604),$(q 402),$(q 101),$(q 304),array[$(q 410)]::uuid[])"
PGAPPNAME=menu_revoke sql -c "begin; select $ns.revoke_coach($(q 604),$(q 402),$(q 101),$(q 304)); select pg_sleep(4); commit" >"$d/menu-revoke" 2>&1 & rev=$!
wait_event menu_revoke "wait_event='PgSleep'"
PGAPPNAME=menu_revoked sql -c "$(actor 304) $(menu 903 753 '別メニュー')" >"$d/menu-revoked" 2>&1 & writer=$!
wait_event menu_revoked "wait_event_type='Lock'"
wait "$rev"
if wait "$writer"; then echo 'Revoked menu creator succeeded' >&2; exit 1; fi
grep -F '42501' "$d/menu-revoked"
must "select count(*) from $ns.menu_receipts" 1
must "select count(*) from training_menus" 1
must "select count(*) from notifications where reference_id=$(q 751)" 2
echo 'PASS native scoped menu: concurrent replay, duplicate and revoked publish; single menu/target and two notices'

# A manager moves a coach to another site while the old-site writer waits.
sql -c "insert into team_locations values($(q 411),$(q 402),'B',true,$bit); insert into athletes(id,team_id,name,status) values($(q 502),$(q 402),'架空B選手','active'); insert into athlete_locations values($(q 402),$(q 502),$(q 411)); insert into practice_week_090 values($(q 402),$(q 502),$bit);"
change="select public.external_manager_change_locations_315($(q 901),$(q 402),$(q 302),0,array[$(q 411)]::uuid[])"
PGAPPNAME=scope_change sql -c "begin; $(actor 101) $change; select pg_sleep(4); commit" >"$d/change" 2>&1 & change_pid=$!
wait_event scope_change "wait_event='PgSleep'"
PGAPPNAME=old_scope sql -c "$(actor 302) $(create 804 704 '旧拠点の新規練習')" >"$d/old-scope" 2>&1 & writer=$!
wait_event old_scope "wait_event_type='Lock'"
wait "$change_pid"
if wait "$writer"; then echo 'Former site write succeeded' >&2; exit 1; fi
grep -F '42501' "$d/old-scope"
must "select scope_revision from $ns.coach_receipts where request_id=$(q 602)" 1
must "select location_id from $ns.coach_location_scope where request_id=$(q 602)" "$(uid 411)"
must "select count(*) from $ns.scope_changes" 1
check_one
must "$(actor 101) $change" 1
must "$(actor 302) select public.external_location_create_practice_315($(q 805),$(q 705),$(q 402),$(q 411),$day,'B練習','09:00','10:30','集合')" "$(uid 705)"
must "select athlete_id from event_attendance where event_id=$(q 705)" "$(uid 502)"
echo 'PASS native scope change: old site concurrent write denied, audited new scope and replay'

# Current manager approves the same source absence only once. The target's
# deferred practice-location constraint is the exact live definition, so the
# matching approved request must exist at commit, not just at API receipt.
must "$(actor 103) update event_attendance set status='absent',reason='架空欠席' where team_id=$(q 402) and event_id=$(q 701) and athlete_id=$(q 501) returning status" absent
request="$(sql -c "$(actor 106) select public.submit_makeup_request($(q 402),$(q 501),$(q 701),$(q 705))")"
approval="select public.decide_makeup_request($(q 402),'$request',true)"
PGAPPNAME=makeup_first sql -c "begin; $(actor 101) $approval; select pg_sleep(4); commit" >"$d/makeup-first" 2>&1 & first=$!
wait_event makeup_first "wait_event='PgSleep'"
PGAPPNAME=makeup_retry sql -c "$(actor 101) $approval" >"$d/makeup-retry" 2>&1 & retry=$!
wait_event makeup_retry "wait_event_type='Lock'"
wait "$first"
if wait "$retry"; then echo 'Concurrent approval succeeded twice' >&2; exit 1; fi
grep -F 'No pending request' "$d/makeup-retry"
must "select count(*) from $ns.makeup_receipts where request_id='$request'" 1
must "select count(*) from $ns.event_targets where request_id=$(q 805)" 1
must "select count(*) from event_attendance where event_id=$(q 705) and status='attending'" 2
must "select count(*) from notifications where reference_id='$request' and title='振替申請が承認されました'" 2
must "$(actor 103) select count(*) from team_events where id=$(q 705)" 1
must "$(actor 302) select count(*) from public.external_location_responses_315($(q 402),$(q 705))" 2

# A parent link removed while approval waits invalidates the pending request.
must "$(actor 301) $(create 806 706 '東練習2')" "$(uid 706)"
must "$(actor 302) select public.external_location_create_practice_315($(q 807),$(q 707),$(q 402),$(q 411),$day,'B練習2','09:00','10:30','集合')" "$(uid 707)"
must "$(actor 103) update event_attendance set status='absent',reason='架空欠席' where team_id=$(q 402) and event_id=$(q 706) and athlete_id=$(q 501) returning status" absent
request2="$(sql -c "$(actor 106) select public.submit_makeup_request($(q 402),$(q 501),$(q 706),$(q 707))")"
PGAPPNAME=makeup_unlink sql -c "begin; delete from parent_links where team_id=$(q 402) and athlete_id=$(q 501) and parent_user_id=$(q 106); select pg_sleep(4); commit" >"$d/makeup-unlink" 2>&1 & unlink=$!
wait_event makeup_unlink "wait_event='PgSleep'"
PGAPPNAME=makeup_denied sql -c "$(actor 101) select public.decide_makeup_request($(q 402),'$request2',true)" >"$d/makeup-denied" 2>&1 & writer=$!
wait_event makeup_denied "wait_event_type='Lock'"
wait "$unlink"
if wait "$writer"; then echo 'Approval from revoked parent request succeeded' >&2; exit 1; fi
grep -F '42501' "$d/makeup-denied"
must "select status from makeup_requests where id='$request2'" pending
must "select count(*) from $ns.makeup_receipts where request_id='$request2'" 0
must "select count(*) from event_attendance where event_id=$(q 707)" 1
must "select count(*) from notifications where reference_id='$request2' and title='振替申請が承認されました'" 0
echo 'PASS native scoped makeup: observed concurrent approval and parent-link revocation, approved guest/receipt/notifications exactly once'

# Scoped event edits: concurrent replay/stale update, cancellation versus
# new makeup in both lock orders, and scope revocation during an edit.
must "$(actor 301) $(create 808 708 '東編集練習')" "$(uid 708)"
edit() {
 printf "select public.external_location_update_practice_315(%s,%s,%s,%s,'%s','%s','%s','%s',%s)" "$(q "$1")" "$(q 402)" "$(q "$2")" "$3" "$4" "$5" "$6" "$7" "$8"
}
call="$(edit 951 708 0 '東変更' '09:30' '11:00' '新集合' false)"
PGAPPNAME=edit_first sql -c "begin; $(actor 301) $call; select pg_sleep(4); commit" >"$d/edit-first" 2>&1 & first=$!
wait_event edit_first "wait_event='PgSleep'"
PGAPPNAME=edit_retry sql -c "$(actor 301) $call" >"$d/edit-retry" 2>&1 & retry=$!
wait_event edit_retry "wait_event_type='Lock'"
PGAPPNAME=edit_stale sql -c "$(actor 301) $(edit 952 708 0 '旧変更' '09:00' '10:00' '旧集合' false)" >"$d/edit-stale" 2>&1 & stale=$!
wait_event edit_stale "wait_event_type='Lock'"
wait "$first"; wait "$retry"
grep -Fx 1 "$d/edit-retry"
if wait "$stale"; then echo 'Stale concurrent edit succeeded' >&2; exit 1; fi
grep -F 'PT409' "$d/edit-stale"
must "select revision from $ns.event_edit_versions where event_id=$(q 708)" 1
must "select count(*) from $ns.event_edit_receipts where event_id=$(q 708)" 1
must "select count(*) from notifications where reference_id=$(q 708) and title='予定の変更'" 2
must "select count(*) from event_attendance where event_id=$(q 708)" 1

# Source and target locks serialize cancellation versus pending request.
must "$(actor 302) select public.external_location_create_practice_315($(q 809),$(q 709),$(q 402),$(q 411),$day,'B編集練習','09:00','10:30','集合')" "$(uid 709)"
must "$(actor 103) update event_attendance set status='absent',reason='架空欠席' where event_id=$(q 708) and athlete_id=$(q 501) returning status" absent
request_edit="select public.submit_makeup_request($(q 402),$(q 501),$(q 708),$(q 709))"
PGAPPNAME=edit_submit_first sql -c "begin; $(actor 103) $request_edit; select pg_sleep(4); commit" >"$d/edit-submit-first" 2>&1 & first=$!
wait_event edit_submit_first "wait_event='PgSleep'"
# Existing manager's broad update is guarded as well as the new scoped API.
PGAPPNAME=edit_manager_cancel sql -c "$(actor 101) update team_events set cancelled=true where id=$(q 709)" >"$d/edit-manager-cancel" 2>&1 & cancel=$!
wait_event edit_manager_cancel "wait_event_type='Lock'"
PGAPPNAME=edit_coach_cancel sql -c "$(actor 301) $(edit 953 708 1 '東変更' '09:30' '11:00' '新集合' true)" >"$d/edit-coach-cancel" 2>&1 & cancel_coach=$!
wait_event edit_coach_cancel "wait_event_type='Lock'"
wait "$first"
for pid in "$cancel" "$cancel_coach"; do if wait "$pid"; then echo 'Cancellation orphaned a pending makeup' >&2; exit 1; fi; done
grep -F '22023' "$d/edit-manager-cancel"
grep -F '22023' "$d/edit-coach-cancel"
must "select count(*) from makeup_requests where source_event_id=$(q 708) and target_event_id=$(q 709) and status='pending'" 1
must "select count(*) from team_events where id in ($(q 708),$(q 709)) and cancelled" 0

# Reverse order: canceled target is not eligible for a newly submitted request.
must "$(actor 301) $(create 810 710 '東編集練習2')" "$(uid 710)"
must "$(actor 302) select public.external_location_create_practice_315($(q 811),$(q 711),$(q 402),$(q 411),$day,'B編集練習2','09:00','10:30','集合')" "$(uid 711)"
must "$(actor 103) update event_attendance set status='absent',reason='架空欠席' where event_id=$(q 710) and athlete_id=$(q 501) returning status" absent
PGAPPNAME=edit_cancel_first sql -c "begin; $(actor 302) $(edit 954 711 0 'B編集練習2' '09:00' '10:30' '集合' true); select pg_sleep(4); commit" >"$d/edit-cancel-first" 2>&1 & first=$!
wait_event edit_cancel_first "wait_event='PgSleep'"
PGAPPNAME=edit_submit_later sql -c "$(actor 103) select public.submit_makeup_request($(q 402),$(q 501),$(q 710),$(q 711))" >"$d/edit-submit-later" 2>&1 & submit=$!
wait_event edit_submit_later "wait_event_type='Lock'"
wait "$first"
if wait "$submit"; then echo 'Makeup on cancelled target succeeded' >&2; exit 1; fi
grep -E 'Invalid target|Invalid scoped target' "$d/edit-submit-later"
must "select count(*) from makeup_requests where target_event_id=$(q 711)" 0
must "select cancelled from team_events where id=$(q 711)" t
must "$(actor 302) $(edit 954 711 0 'B編集練習2' '09:00' '10:30' '集合' true)" 1
must "select count(*) from event_attendance where event_id=$(q 711)" 1

PGAPPNAME=edit_revoke sql -c "begin; select $ns.revoke_coach($(q 601),$(q 402),$(q 101),$(q 301)); select pg_sleep(4); commit" >"$d/edit-revoke" 2>&1 & first=$!
wait_event edit_revoke "wait_event='PgSleep'"
PGAPPNAME=edit_revoked sql -c "$(actor 301) $(edit 955 710 0 '失効後変更' '09:00' '10:30' '集合' false)" >"$d/edit-revoked" 2>&1 & edit_revoked=$!
wait_event edit_revoked "wait_event_type='Lock'"
wait "$first"
if wait "$edit_revoked"; then echo 'Revoked edit succeeded' >&2; exit 1; fi
grep -F '42501' "$d/edit-revoked"
must "select title from team_events where id=$(q 710)" 東編集練習2
must "select count(*) from $ns.event_edit_receipts where request_id=$(q 955)" 0
echo 'PASS native scoped event edit: concurrent replay/stale rejection, pending makeup cancellation locks both ways, revocation'

# Invitation creation, concurrent acceptance/revocation, and live session
# revocation under actual PostgreSQL locks. All identities are synthetic.
issue_invite() {
 printf "select public.external_manager_issue_coach_invite_315(%s,%s,'scoped-%s@example.invalid',array[%s]::uuid[],%s)" "$(q "$1")" "$(q 402)" "$3" "$(q "$4")" "$(q "$2")"
}
accept_invite() { printf "select public.external_accept_coach_invite_315(%s)" "$(q "$1")"; }
revoke_invite() { printf "select public.external_manager_revoke_coach_invite_315(%s,%s)" "$(q 402)" "$(q "$1")"; }
invite_call="$(issue_invite 1501 1601 310 410)"
PGAPPNAME=invite_first sql -c "begin; $(actor 101) $invite_call; select pg_sleep(4); commit" >"$d/invite-first" 2>&1 & first=$!
wait_event invite_first "wait_event='PgSleep'"
PGAPPNAME=invite_retry sql -c "$(actor 101) $invite_call" >"$d/invite-retry" 2>&1 & retry=$!
wait_event invite_retry "wait_event_type='Lock'"
PGAPPNAME=invite_duplicate sql -c "$(actor 101) $(issue_invite 1502 1602 310 411)" >"$d/invite-duplicate" 2>&1 & duplicate=$!
wait_event invite_duplicate "wait_event_type='Lock'"
wait "$first"; wait "$retry"
grep -Fx "$(uid 1501)" "$d/invite-retry"
if wait "$duplicate"; then echo 'Duplicate pending coach invitation succeeded' >&2; exit 1; fi
grep -F 'PT409' "$d/invite-duplicate"
must "select count(*) from $ns.coach_invites where intended_email='scoped-310@example.invalid'" 1

# Acceptance first: simultaneous acceptance returns the same grant, while
# pending-invite revocation must not undo a completed grant.
accept_call="$(accept_invite 1601)"
PGAPPNAME=invite_accept_first sql -c "begin; $(actor 310) $accept_call; select pg_sleep(4); commit" >"$d/invite-accept-first" 2>&1 & first=$!
wait_event invite_accept_first "wait_event='PgSleep'"
PGAPPNAME=invite_accept_retry sql -c "$(actor 310) $accept_call" >"$d/invite-accept-retry" 2>&1 & retry=$!
wait_event invite_accept_retry "wait_event_type='Lock'"
PGAPPNAME=invite_cancel_later sql -c "$(actor 101) $(revoke_invite 1501)" >"$d/invite-cancel-later" 2>&1 & cancel=$!
wait_event invite_cancel_later "wait_event_type='Lock'"
wait "$first"; wait "$retry"
grep -Fx "$(uid 402)" "$d/invite-accept-retry"
if wait "$cancel"; then echo 'Accepted invitation revoked as pending' >&2; exit 1; fi
grep -F 'PT409' "$d/invite-cancel-later"
must "select count(*) from $ns.coach_receipts where request_id=$(q 1501) and coach_id=$(q 310) and revoked_at is null" 1
must "select count(*) from $ns.coach_location_scope where request_id=$(q 1501)" 1
must "select count(*) from team_members where user_id=$(q 310)" 0

# Reverse order: a revoked invitation cannot create a grant after waiting.
must "$(actor 101) $(issue_invite 1503 1603 311 410)" "$(uid 1503)"
PGAPPNAME=invite_cancel_first sql -c "begin; $(actor 101) $(revoke_invite 1503); select pg_sleep(4); commit" >"$d/invite-cancel-first" 2>&1 & first=$!
wait_event invite_cancel_first "wait_event='PgSleep'"
PGAPPNAME=invite_accept_later sql -c "$(actor 311) $(accept_invite 1603)" >"$d/invite-accept-later" 2>&1 & accept_pid=$!
wait_event invite_accept_later "wait_event_type='Lock'"
wait "$first"
if wait "$accept_pid"; then echo 'Revoked invitation accepted' >&2; exit 1; fi
grep -F '42501' "$d/invite-accept-later"
must "select count(*) from $ns.coach_receipts where request_id=$(q 1503)" 0

# A deleted auth session cannot be used to accept while the row lock waits.
must "$(actor 101) $(issue_invite 1504 1604 312 411)" "$(uid 1504)"
PGAPPNAME=invite_session_delete sql -c "begin; delete from auth.sessions where user_id=$(q 312); select pg_sleep(4); commit" >"$d/invite-session-delete" 2>&1 & first=$!
wait_event invite_session_delete "wait_event='PgSleep'"
PGAPPNAME=invite_session_accept sql -c "$(actor 312) $(accept_invite 1604)" >"$d/invite-session-accept" 2>&1 & accept_pid=$!
wait_event invite_session_accept "wait_event_type='Lock'"
wait "$first"
if wait "$accept_pid"; then echo 'Removed session accepted invitation' >&2; exit 1; fi
grep -F '42501' "$d/invite-session-accept"
must "select count(*) from $ns.coach_receipts where request_id=$(q 1504)" 0

must "$(actor 101) select public.external_manager_revoke_location_coach_315($(q 402),$(q 310),0)" t
if sql -c "$(actor 310) $(accept_invite 1601)" >"$d/invite-replay-revoked" 2>&1; then echo 'Revoked grant resurrected by invite' >&2; exit 1; fi
grep -F '42501' "$d/invite-replay-revoked"
must "select count(*) from $ns.coach_receipts where request_id=$(q 1501) and revoked_at is not null" 1
echo 'PASS native scoped coach invites: concurrent issue/replay, acceptance and revocation both orders, session deletion, no broad membership or resurrection'
