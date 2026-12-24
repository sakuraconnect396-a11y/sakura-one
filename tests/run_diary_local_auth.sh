#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
db=''
auth=''
api=''
bridge=''
mail=''
cleanup() {
  for container in "$bridge" "$api" "$auth" "$mail" "$db"; do
    if [[ -n "$container" ]]; then docker stop "$container" >/dev/null 2>&1 || true; fi
  done
}
trap cleanup EXIT
db=$(docker run -d --rm --network none -e POSTGRES_HOST_AUTH_METHOD=trust postgres:17-alpine)
psql_fixture() { docker exec -i "$db" psql -X -q -v ON_ERROR_STOP=1 -U postgres -d postgres "$@"; }
for i in {1..20}; do if docker exec "$db" pg_isready -h 127.0.0.1 -U postgres >/dev/null 2>&1; then break; fi; sleep 1; done
psql_fixture < tests/diary_fixture.sql
for migration in supabase/migrations/20261211*.sql; do psql_fixture < "$migration"; done
psql_fixture < drafts/training_diary_scores.sql
psql_fixture < drafts/athlete_competition_category.sql
psql_fixture < tests/diary_checks.sql
psql_fixture <<'SQL'
insert into public.team_members values ('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000002','athlete');
create or replace function auth.uid() returns uuid language sql stable as $$select coalesce(nullif(current_setting('request.jwt.claim.sub',true),''),nullif(current_setting('request.jwt.claims',true),'')::jsonb->>'sub')::uuid$$;
create role fixture_gateway login;
grant anon,authenticated to fixture_gateway;
create extension pgcrypto;
alter table public.teams add column name text not null default 'Synthetic Team';
alter table public.athletes add column grade text;
alter table public.training_logs add column weather text, add column fatigue integer, add column duration_minutes integer, add column sleep_hours numeric, add column weight_kg numeric;
grant update(duration_minutes) on public.training_logs to authenticated;
create function public.can_manage_attendance(t uuid,a uuid) returns boolean language sql security definer set search_path='' as $$select public.is_team_member(t) and exists(select 1 from public.athletes x where x.team_id=t and x.id=a and x.status='active' and (x.user_id=auth.uid() or exists(select 1 from public.parent_links l where l.team_id=t and l.athlete_id=a and l.parent_user_id=auth.uid())))$$;
alter table public.team_members add foreign key (team_id) references public.teams(id);
alter table public.team_members enable row level security;
grant select on public.teams,public.team_members to authenticated;
create policy own_fixture_memberships on public.team_members for select to authenticated using (user_id=auth.uid());

SQL
psql_fixture < drafts/team_locations.sql
psql_fixture < drafts/location_weekdays_105.sql
psql_fixture < drafts/training_diary_venue.sql
psql_fixture < drafts/training_ranking_preferences.sql
psql_fixture < drafts/shared_distance_ranking.sql
psql_fixture <<'SQL'
insert into public.training_metric_definitions(team_id,label,unit) values ('00000000-0000-0000-0000-000000000001','練習時間','分');
insert into public.team_locations(id,team_id,name) values ('51000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000001','Fixture East'),
 ('51000000-0000-0000-0000-000000000002','00000000-0000-0000-0000-000000000001','Fixture West'),
 ('51000000-0000-0000-0000-000000000003','00000000-0000-0000-0000-000000000001','Fixture Central');
SQL
key=isolated-diary-fixture-jwt-key-not-for-production
auth_mail=(-e GOTRUE_MAILER_AUTOCONFIRM=true)
if [[ "${SAKURA_TEST_AUTH_BROWSER:-0}" == 1 ]]; then
  # Shares the PostgreSQL container's loopback-only network; no real mail delivery.
  mail=$(docker run -d --rm --network "container:$db" axllent/mailpit:v1.35.0)
  auth_mail=(-e GOTRUE_SMTP_MAX_FREQUENCY=1s -e GOTRUE_MAILER_AUTOCONFIRM=false -e GOTRUE_SMTP_HOST=127.0.0.1
    -e GOTRUE_SMTP_PORT=1025 -e GOTRUE_SMTP_ADMIN_EMAIL=fixture@example.invalid
    -e GOTRUE_URI_ALLOW_LIST=http://127.0.0.1:18766/)
fi
auth=$(docker run -d --rm --network "container:$db" \
  -e API_EXTERNAL_URL=http://127.0.0.1:9999 -e GOTRUE_API_HOST=127.0.0.1 \
  -e GOTRUE_API_PORT=9999 -e GOTRUE_SITE_URL=http://127.0.0.1:9999 \
  -e GOTRUE_DB_DRIVER=postgres -e GOTRUE_DB_NAMESPACE=auth \
  -e 'GOTRUE_DB_DATABASE_URL=postgres://postgres@127.0.0.1/postgres?sslmode=disable&search_path=auth' \
  -e GOTRUE_JWT_SECRET="$key" -e GOTRUE_JWT_AUD=authenticated \
  -e GOTRUE_JWT_DEFAULT_GROUP_NAME=authenticated -e GOTRUE_EXTERNAL_EMAIL_ENABLED=true \
  "${auth_mail[@]}" supabase/gotrue:v2.177.0)
for i in {1..20}; do if docker exec "$db" wget -Y off -qO /dev/null http://127.0.0.1:9999/health 2>/dev/null; then break; fi; sleep 1; done
psql_fixture <<'SQL'
insert into auth.users (id, instance_id, aud, role, email, encrypted_password, email_confirmed_at, raw_app_meta_data,
                        confirmation_token, recovery_token, email_change_token_new, email_change,
                        created_at, updated_at)
select ('10000000-0000-0000-0000-' || lpad(i::text,12,'0'))::uuid,
       '00000000-0000-0000-0000-000000000000'::uuid,'authenticated','authenticated','diary-role-'||i||'@example.invalid',
       public.crypt('diary-fixture-password',public.gen_salt('bf')),now(),'{"provider":"email","providers":["email"]}'::jsonb,'','','','',now(),now()
from generate_series(1,7) i;
insert into auth.identities (provider_id, user_id, identity_data, provider, created_at, updated_at)
select id::text, id, jsonb_build_object('sub',id,'email',email,'email_verified',true),'email',now(),now()
from auth.users where email like 'diary-role-%@example.invalid';
insert into public.team_members values ('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000006','parent');
delete from public.team_members where user_id='10000000-0000-0000-0000-000000000006';
SQL
api=$(docker run -d --rm --network "container:$db" \
  -e PGRST_DB_URI=postgres://fixture_gateway@127.0.0.1/postgres -e PGRST_DB_SCHEMAS=public \
  -e PGRST_DB_ANON_ROLE=anon -e PGRST_SERVER_HOST=127.0.0.1 -e PGRST_JWT_SECRET="$key" \
  postgrest/postgrest:v12.2.12)
docker run --rm -i --network "container:$db" -e FIXTURE_JWT_KEY="$key" \
  -e FIXTURE_REAL_AUTH=1 python:3.12-alpine python - < tests/diary_postgrest.py

if [[ "${SAKURA_TEST_AUTH_BROWSER:-0}" == 1 ]]; then
  # Mirror the athlete DELETE policy for the isolated browser only.
  psql_fixture -c "create policy calendar_delete_own on public.training_logs for delete to authenticated using (public.is_team_member(team_id) and exists(select 1 from public.athletes a where a.id=training_logs.athlete_id and a.team_id=training_logs.team_id and a.user_id=auth.uid() and a.status='active'));"
  psql_fixture < tests/sibling_fixture.sql
  psql_fixture < tests/multisite_billing_fixture.sql
  psql_fixture < drafts/parent_withdrawn_records.sql
  psql_fixture -c "update public.training_logs set weather='小雨' where detail='Synthetic B diary';"
  psql_fixture < drafts/training_diary_environment.sql
  psql_fixture < tests/season_schedule_fixture.sql
  psql_fixture < drafts/season_schedule_037.sql
  psql_fixture -c "update public.team_events set end_date='2026-12-13' where title='Additional practice' and location='Fixture Central';"
  psql_fixture < drafts/athlete_development_038.sql
  psql_fixture < drafts/training_management_039.sql
  psql_fixture < drafts/staff_dashboard_040.sql
  psql_fixture < drafts/diary_pre_fatigue_v1.sql
  psql_fixture < drafts/attendance_history_v1.sql
  psql_fixture < drafts/weekly_attendance_090.sql
  psql_fixture < tests/weekly_attendance_090.sql
  # Match only the family-week column contract here; the reduced billing fixture
  # does not contain the live fee policies used by family_course_age_v1.sql.
  psql_fixture -c "alter table public.practice_week_090 add column age_band text check(age_band in ('elementary','secondary_plus')); grant update(age_band) on public.practice_week_090 to authenticated;"
  # location_weekdays_105 was already applied before venue seed/auth checks.
  psql_fixture < drafts/coach_regular_practice_counts_v1.sql
  psql_fixture -c "alter table public.monthly_fees add column paid_at timestamptz;"
  psql_fixture < drafts/organization_finance_041.sql
  psql_fixture < drafts/club_membership_042.sql
  psql_fixture < drafts/club_analytics_043.sql
  psql_fixture < drafts/club_inventory_044.sql
  psql_fixture < drafts/staff_operations_045.sql
  psql_fixture < drafts/annual_reports_046.sql
  psql_fixture < drafts/school_activity_047.sql
  psql_fixture < drafts/competitive_team_report_048.sql
  psql_fixture < drafts/trip_plans_049.sql
  psql_fixture -c "alter table public.teams add column if not exists direct_chat_enabled boolean default false not null; update public.teams set direct_chat_enabled=true where id='00000000-0000-0000-0000-000000000001';"
  psql_fixture < drafts/team_notes_052.sql
  psql_fixture < drafts/team_note_audience_v1.sql
  psql_fixture < drafts/team_polls_052.sql
  psql_fixture < drafts/team_messages_052.sql
  psql_fixture < drafts/chat_scoped_dispatch_v1.sql
  psql_fixture < drafts/chat_legacy_cutover_state_v1.sql
  psql_fixture < drafts/chat_team_readonly_v1.sql

  psql_fixture < drafts/former_athlete_exit_preview_v1.sql
  psql_fixture < drafts/former_athlete_archive_v1.sql
  psql_fixture <<'ARCHIVE_FIXTURE'
insert into public.teams(id,name) values ('00000000-0000-0000-0000-000000000096','Synthetic Former Team');
insert into public.athletes (id,team_id,user_id,status,name,event)
values ('11000000-0000-0000-0000-000000000096','00000000-0000-0000-0000-000000000096',
        '10000000-0000-0000-0000-000000000007','graduated','Synthetic archive athlete','1500m');
insert into public.training_logs(team_id,athlete_id,log_date,detail,distance_km)
values ('00000000-0000-0000-0000-000000000096','11000000-0000-0000-0000-000000000096',
        '2026-11-01','卒業前の架空日誌',5.25);
insert into public.competition_records(team_id,athlete_id,competition_date,competition_name,event,result_value,result_unit,approval_status,official)
values ('00000000-0000-0000-0000-000000000096','11000000-0000-0000-0000-000000000096',
        '2026-11-01','過去の架空大会','1500m',282.4,'seconds','approved',true);
-- Account 7 is archive-only; 6 must stay independent for the staff checks.
-- Model the app's observable REST contract for a restricted, retained legacy
-- membership without changing the borrowed fixture rules for the other teams.
insert into public.team_members(team_id,user_id,role) values
 ('00000000-0000-0000-0000-000000000096','10000000-0000-0000-0000-000000000007','athlete'),
 ('00000000-0000-0000-0000-000000000096','10000000-0000-0000-0000-000000000002','athlete');
alter table public.teams enable row level security;
create policy fixture_team_visibility on public.teams for select to authenticated
 using (id<>'00000000-0000-0000-0000-000000000096');
ARCHIVE_FIXTURE
  psql_fixture <<'CHAT_FIXTURE'
begin;
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
select public.team_messages_write_052(
 '00000000-0000-0000-0000-000000000001','89000000-0000-0000-0000-000000000080',
 'send','切替前の架空の旧チャット','架空',null);
reset role;
select private.set_legacy_chat_readonly_v1('00000000-0000-0000-0000-000000000001',true);
commit;
CHAT_FIXTURE

  docker kill --signal=SIGUSR1 "$api" >/dev/null
  bridge=$(docker run -d --rm --network "container:$db" python:3.12-alpine sleep 300)
  SAKURA_AUTH_BRIDGE="$bridge" python -B tests/diary_local_auth_browser.py
  # Use the captured legacy RPC, not a browser stub or a new production migration.
  sed -n '/^CREATE OR REPLACE FUNCTION public.register_event_athletes(/,/^grant execute on function public.register_event_athletes(/p' \
    tests/fixtures/legacy_catalog_schema.sql | psql_fixture
  # Use the captured record approval trigger, insert policies and column grant
  # against the disposable fixture, not a browser stub or a deployment migration.
  psql_fixture <<'COMPETITION_REGISTRATION_FIXTURE'
alter table public.teams add column if not exists record_approval_required boolean not null default true;
alter table public.competition_records add column notes text, add column approved_at timestamptz,
  add column approved_by uuid, add column created_at timestamptz not null default now(),
  add column created_by uuid;
update public.competition_records set created_by='10000000-0000-0000-0000-000000000001';
alter table public.competition_records alter column created_by set default auth.uid(), alter column created_by set not null;
COMPETITION_REGISTRATION_FIXTURE
  sed -n '/^CREATE OR REPLACE FUNCTION public.check_record_approval()/,/^revoke all on function public.check_record_approval()/p;
    /^create policy "records_athlete_insert"/,/;$/p; /^create policy "records_coach_manage"/p;
    /^CREATE TRIGGER record_approval_check/p; /^grant insert .* on public\."competition_records" to authenticated;$/p' \
    tests/fixtures/legacy_catalog_schema.sql | psql_fixture
  psql_fixture <<'ATTENDANCE_REGISTRATION_FIXTURE'
-- The production catalog grants the same insert columns and restricts creation to coaches.
grant insert(id,team_id,name,grade,event,status) on public.athletes to authenticated;
create policy fixture_roster_create on public.athletes for insert to authenticated
with check (public.is_team_coach(team_id) and user_id is null);
insert into public.team_events(team_id,id,title,event_date,event_type,cancelled,attendance_required)
values ('00000000-0000-0000-0000-000000000001','70000000-0000-0000-0000-000000000074',
        '隔離ブラウザーの参加対象登録','2026-12-18','competition',false,true);
insert into public.event_attendance(team_id,event_id,athlete_id,status,reason)
select team_id,'70000000-0000-0000-0000-000000000074',id,'absent','元の架空の欠席理由'
from public.athletes where team_id='00000000-0000-0000-0000-000000000001' and name='Synthetic A';
ATTENDANCE_REGISTRATION_FIXTURE
  docker kill --signal=SIGUSR1 "$api" >/dev/null
  docker rm -f "$bridge" >/dev/null 2>&1 || true
  bridge=$(docker run -d --rm --network "container:$db" python:3.12-alpine sleep 300)
  SAKURA_AUTH_BRIDGE="$bridge" SAKURA_REGISTRATION_BROWSER_ONLY=1 python -B tests/diary_local_auth_browser.py
  psql_fixture <<'ATTENDANCE_REGISTRATION_ASSERT'
begin;
do $$
declare event_id_fixture uuid := '70000000-0000-0000-0000-000000000074';
begin
  if (select count(*) from public.event_attendance where event_id=event_id_fixture) <> 2
  or not exists (select 1 from public.event_attendance ea join public.athletes a
                on a.team_id=ea.team_id and a.id=ea.athlete_id
                where ea.event_id=event_id_fixture and a.name='Synthetic B' and ea.status='attending'
                and ea.updated_by='10000000-0000-0000-0000-000000000001')
  or not exists (select 1 from public.event_attendance ea join public.athletes a
                on a.team_id=ea.team_id and a.id=ea.athlete_id
                where ea.event_id=event_id_fixture and a.name='Synthetic A' and ea.status='absent'
                and ea.reason='元の架空の欠席理由') then
    raise exception 'Attendance registration changed an existing response or did not record the coach';
  end if;
end $$;
delete from public.event_attendance where event_id='70000000-0000-0000-0000-000000000074';
delete from public.notifications where reference_id='70000000-0000-0000-0000-000000000074';
delete from public.team_events where id='70000000-0000-0000-0000-000000000074';
do $$ begin
 if (select count(*) from public.athletes
     where team_id='00000000-0000-0000-0000-000000000001' and name='隔離ブラウザーの架空新規選手') <> 1
 then raise exception 'Expected exactly one new athlete from the browser'; end if;
end $$;
delete from public.athletes where team_id='00000000-0000-0000-0000-000000000001' and name='隔離ブラウザーの架空新規選手';
drop policy fixture_roster_create on public.athletes;
revoke insert(id,team_id,name,grade,event,status) on public.athletes from authenticated;
commit;
ATTENDANCE_REGISTRATION_ASSERT
  psql_fixture <<'COMPETITION_REGISTRATION_ASSERT'
do $$ begin
  if (select count(*) from public.competition_records
      where competition_name in ('隔離コーチの架空マラソン','隔離選手の架空マラソン')) <> 2
  or not exists (select 1 from public.competition_records where competition_name='隔離コーチの架空マラソン'
       and result_value=9308.125 and athlete_id='20000000-0000-0000-0000-000000000001'
       and created_by='10000000-0000-0000-0000-000000000001' and approved_by=created_by
       and approved_at is not null and approval_status='approved')
  or not exists (select 1 from public.competition_records where competition_name='隔離選手の架空マラソン'
       and result_value=9369.125 and athlete_id='20000000-0000-0000-0000-000000000001'
       and created_by='10000000-0000-0000-0000-000000000002' and approved_by is null
       and approved_at is null and approval_status='pending')
  then raise exception 'Competition recovery did not preserve exact record count, owner, value or approval'; end if;
end $$;
COMPETITION_REGISTRATION_ASSERT
  # The next REST regression exercises the pre-cutover contract independently.
  # Roll back the fixture flag and withdraw the isolated history seed.
  psql_fixture <<'CHAT_FIXTURE_RESET'
begin;
select private.set_legacy_chat_readonly_v1('00000000-0000-0000-0000-000000000001',false);
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
do $$ begin
 if public.team_messages_write_052(
  '00000000-0000-0000-0000-000000000001','89000000-0000-0000-0000-000000000080',
  'archive',null,null,1) is distinct from true
 then raise exception 'Cutover fixture was not restored'; end if;
end $$;
commit;
CHAT_FIXTURE_RESET
  psql_fixture < tests/season_schedule_checks.sql
  psql_fixture < tests/athlete_development_checks.sql
  psql_fixture < tests/training_management_checks.sql
  psql_fixture < tests/staff_dashboard_checks.sql
  psql_fixture <<'SQL'
begin;
set local role authenticated;
set local request.jwt.claim.sub = '10000000-0000-0000-0000-000000000003';
do $$
declare
 unrelated uuid := '11000000-0000-0000-0000-000000000003';
 changed integer;
begin
 update public.training_logs set environment='{"humidity":1}' where detail='ブラウザから保存した架空日誌';
 get diagnostics changed=row_count;
 if changed<>0 then raise exception 'Parent could edit diary environment'; end if;
 if (select count(*) from public.training_logs where location_id is not null and environment is null) <> 2
 then raise exception 'Blank environment was not stored as NULL'; end if;
 if (select count(*) from public.parent_links) <> 3 then raise exception 'Expected three linked athletes'; end if;
 if (select count(*) from public.athlete_locations) <> 3 then raise exception 'Expected the same athlete at three sites'; end if;
 if (select array_agg(distance_km order by location_id) from public.training_logs where location_id is not null)
    is distinct from array[6.25,4.75,3.50]::numeric[]
 then raise exception 'Expected one actual distance entry per site'; end if;
 if exists(select 1 from public.training_logs where athlete_id=unrelated)
    or exists(select 1 from public.competition_records where athlete_id=unrelated)
    or exists(select 1 from public.monthly_fees where athlete_id=unrelated)
    or exists(select 1 from public.event_attendance where athlete_id=unrelated)
 then raise exception 'Unlinked athlete records were visible'; end if;
 update public.event_attendance set status='undecided' where athlete_id=unrelated;
 get diagnostics changed=row_count;
 if changed <> 0 then raise exception 'Unlinked attendance was writable'; end if;
 if (select count(*) from public.event_attendance where status='undecided') <> 5
 then raise exception 'Expected five attendance changes for the three linked athletes'; end if;
end $$;
set local request.jwt.claim.sub = '10000000-0000-0000-0000-000000000002';
do $$
begin
 begin
  update public.training_logs set environment='{"humidity":101}' where detail='ブラウザから保存した架空日誌';
  raise exception 'Out-of-range humidity was accepted';
 exception when check_violation then null;
 end;
end $$;
set local request.jwt.claim.sub = '10000000-0000-0000-0000-000000000003';
reset role;
update public.athletes set status='withdrawn' where id='11000000-0000-0000-0000-000000000001';
set local role authenticated;
do $$
declare
 withdrawn uuid := '11000000-0000-0000-0000-000000000001';
 sibling uuid := '11000000-0000-0000-0000-000000000002';
begin
 if exists(select 1 from public.training_logs where athlete_id=withdrawn)
    or exists(select 1 from public.competition_records where athlete_id=withdrawn)
    or exists(select 1 from public.monthly_fees where athlete_id=withdrawn)
    or exists(select 1 from public.event_attendance where athlete_id=withdrawn)
 then raise exception 'Withdrawn athlete records were visible to the parent'; end if;
 if not exists(select 1 from public.training_logs where athlete_id=sibling)
    or not exists(select 1 from public.competition_records where athlete_id=sibling)
 then raise exception 'The active sibling lost access'; end if;
end $$;
rollback;
SQL
  for part in storage read sharing revision validation summary_settings write_internal parent_consent privacy feedback read_rpc application live_summary deadlines assignments; do
    psql_fixture < "drafts/reflection_${part}_052.sql"
  done
  psql_fixture -c "insert into public.reflection_coach_assignments_052(team_id,athlete_id,coach_id) values ('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000001');"
  psql_fixture -c "insert into private.reflection_assignment_managers_052(team_id,user_id) values ('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000001'); insert into public.team_members(team_id,user_id,role) values ('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000005','coach');"
  docker kill --signal=SIGUSR1 "$api" >/dev/null
  docker run --rm -i --network "container:$db" python:3.12-alpine python - < tests/reflection_real_auth.py
  psql_fixture <<'SQL'
insert into public.athletes(id,team_id,status,name)
values ('20000000-0000-0000-0000-000000000052','00000000-0000-0000-0000-000000000001','active','Synthetic invitee');
insert into public.team_events(team_id,id,title,event_date,event_type,cancelled,attendance_required)
values ('00000000-0000-0000-0000-000000000001','70000000-0000-0000-0000-000000000052',
        'Synthetic invitee practice','2026-12-14','practice',false,true);
insert into public.event_attendance(team_id,event_id,athlete_id,status) values
 ('00000000-0000-0000-0000-000000000001','70000000-0000-0000-0000-000000000052','20000000-0000-0000-0000-000000000052','attending'),
 ('00000000-0000-0000-0000-000000000001','70000000-0000-0000-0000-000000000052','20000000-0000-0000-0000-000000000001','attending');
SQL
  docker run --rm -i --network "container:$db" python:3.12-alpine python - < tests/beta_email_invite_052.py

  # Last: run the reviewed write path only inside this disposable container.
  # The test-only endpoints never enter a migration or the staged website.
  psql_fixture < drafts/former_athlete_exit_rehearsal_v1.sql
  psql_fixture < drafts/former_athlete_exit_ticket_rehearsal_v1.sql
  psql_fixture -c "set sakura.fixture_exit_rest_v1='enabled'" -f - < tests/fixtures/former_exit_rest_v1.sql
  docker kill --signal=SIGUSR1 "$api" >/dev/null
  docker run --rm -i --network "container:$db" python:3.12-alpine python - before-browser < tests/former_exit_real_auth_v1.py
  docker rm -f "$bridge" >/dev/null 2>&1 || true
  bridge=$(docker run -d --rm --network "container:$db" python:3.12-alpine sleep 300)
  SAKURA_AUTH_BRIDGE="$bridge" SAKURA_EXIT_BROWSER_ONLY=1 python -B tests/diary_local_auth_browser.py
  docker run --rm -i --network "container:$db" python:3.12-alpine python - after-browser < tests/former_exit_real_auth_v1.py
fi
