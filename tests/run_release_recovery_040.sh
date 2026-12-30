#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
work=$(mktemp -d)
source_db=''
restore_db=''
local_dirs=()

# Two disposable PostgreSQL clusters, either as containers or as local
# servers. SAKURA_RECOVERY_BACKEND=local runs without Docker on PATH-provided
# PostgreSQL 16+ tools; the default prefers Docker and falls back to local.
if [[ ${SAKURA_RECOVERY_BACKEND:-auto} == docker ]] ||
   { [[ ${SAKURA_RECOVERY_BACKEND:-auto} == auto ]] && command -v docker >/dev/null 2>&1; }; then
  backend=docker
else
  backend=local
  for tool in initdb pg_ctl pg_isready psql pg_dump pg_restore pg_dumpall createdb; do
    command -v "$tool" >/dev/null 2>&1 || {
      printf 'Missing PostgreSQL tool for the local backend: %s\n' "$tool" >&2
      exit 2
    }
  done
fi

stop_db() {
  local instance=$1
  if [[ $backend == docker ]]; then
    docker stop "$instance" >/dev/null 2>&1 || true
  elif [[ -n "$instance" ]]; then
    pg_ctl -D "$instance/data" -m immediate -w stop >/dev/null 2>&1 || true
    rm -rf "$instance"
  fi
}
cleanup() {
  for instance in "$restore_db" "$source_db"; do
    if [[ -n "$instance" ]]; then stop_db "$instance"; fi
  done
  rm -rf "$work"
}
trap cleanup EXIT

start_db() {
  if [[ $backend == docker ]]; then
    local instance
    instance=$(docker run -d --rm --network none -e POSTGRES_HOST_AUTH_METHOD=trust postgres:17-alpine)
    for ((i=0; i<30; i++)); do
      if docker exec "$instance" pg_isready -h 127.0.0.1 -U postgres >/dev/null 2>&1; then
        printf '%s\n' "$instance"
        return
      fi
      sleep 1
    done
    docker stop "$instance" >/dev/null
    return 1
  fi
  local dir
  dir=$(mktemp -d)
  initdb -D "$dir/data" -U postgres -A trust -E UTF8 --no-locale >/dev/null || { rm -rf "$dir"; return 1; }
  pg_ctl -D "$dir/data" -w -o "-h '' -k $dir -p 5432" -l "$dir/server.log" start >/dev/null || { rm -rf "$dir"; return 1; }
  local_dirs+=("$dir")
  printf '%s\n' "$dir"
}
sql() {
  local instance=$1 db=$2
  shift 2
  if [[ $backend == docker ]]; then
    docker exec -i "$instance" psql -X -q -v ON_ERROR_STOP=1 -U postgres -d "$db" "$@"
  else
    psql -X -q -v ON_ERROR_STOP=1 -U postgres -h "$instance" -p 5432 -d "$db" "$@"
  fi
}
archive() {
  local instance=$1 db=$2 file=$3
  if [[ $backend == docker ]]; then
    docker exec "$instance" pg_dump -U postgres --format=custom "$db" >"$file"
    docker exec -i "$instance" pg_restore --list <"$file" >"$file.list"
  else
    pg_dump -U postgres -h "$instance" -p 5432 --format=custom "$db" >"$file"
    pg_restore --list <"$file" >"$file.list"
  fi
  test -s "$file.list"
}
restore() {
  local target=${3:-$restore_db}
  if [[ $backend == docker ]]; then
    docker exec "$target" createdb -U postgres -T template0 "$1"
    docker exec -i "$target" pg_restore -U postgres --exit-on-error --single-transaction -d "$1" <"$2"
  else
    createdb -U postgres -h "$target" -p 5432 -T template0 "$1"
    pg_restore -U postgres -h "$target" -p 5432 --exit-on-error --single-transaction -d "$1" <"$2"
  fi
}
dump_roles() {
  local instance=$1 file=$2
  if [[ $backend == docker ]]; then
    docker exec "$instance" pg_dumpall -U postgres --roles-only --no-role-passwords >"$file"
  else
    pg_dumpall -U postgres -h "$instance" -p 5432 --roles-only --no-role-passwords >"$file"
  fi
}
fingerprint() {
  sql "$@" -At -c "select md5(jsonb_build_array(
    (select jsonb_agg(to_jsonb(t) order by id) from auth.users t),
    (select jsonb_agg(to_jsonb(t) order by id) from public.teams t),
    (select jsonb_agg(to_jsonb(t) order by team_id,user_id,role) from public.team_members t),
    (select jsonb_agg(to_jsonb(t)-'competition_category' order by id) from public.athletes t),
    (select jsonb_agg(to_jsonb(t) order by team_id,athlete_id,parent_user_id) from public.parent_links t),
    (select jsonb_agg(to_jsonb(t)-array['location_id','environment','session_kind'] order by id) from public.training_logs t),
    (select jsonb_agg(to_jsonb(t)-array['calendar_location_id','calendar_closure','calendar_discipline','calendar_goal'] order by id) from public.team_events t),
    (select jsonb_agg(to_jsonb(t) order by team_id,event_id,athlete_id) from public.event_attendance t),
    (select jsonb_agg(to_jsonb(t) order by id) from public.competition_records t)
  )::text)"
}
source_db=$(start_db)
restore_db=$(start_db)
case "${1:-synthetic}" in
  synthetic)
    sql "$source_db" postgres < tests/diary_fixture.sql
    sql "$source_db" postgres < tests/release_035_fixture_extensions.sql
    sql "$source_db" postgres < tests/recovery_040_fixture.sql
    ;;
  catalog)
    sql "$source_db" postgres < tests/fixtures/legacy_catalog_platform.sql
    sql "$source_db" postgres < tests/fixtures/legacy_catalog_schema.sql
    sql "$source_db" postgres < tests/fixtures/legacy_table_grants_v1.sql
    if [[ ${SAKURA_TEST_315_DRIFT:-0} == 1 ]]; then
      # Disposable fixture only. Reproduce observed legacy ACLs and trigger timing.
      # Neither trigger reads settings, sends a message or calls a real handler.
      sql "$source_db" postgres <<'SQL'
grant execute on function public.update_attendance_time() to anon,authenticated;
create function public.fixture_notification_315() returns trigger
language plpgsql as $$begin return new; end$$;
create trigger notification_preference_check before insert on public.notifications
for each row execute function public.fixture_notification_315();
create trigger enqueue_push_after_notification after insert on public.notifications
for each row execute function public.fixture_notification_315();
SQL
    fi
    legacy_metadata=$(sql "$source_db" postgres -At -f - < scripts/v1_catalog_fingerprint.sql)
    if [[ ${SAKURA_TEST_315_DRIFT:-0} == 1 ]]; then
      grep -q '^function_access|34|bf0ef0fe8e078d383725e63a7f70074259309efb415a1c3a32c25403cff3ecc8$' <<<"$legacy_metadata"
      grep -q '^notification_triggers|2|' <<<"$legacy_metadata"
    fi
    grep -q '^client_memberships|2|' <<<"$legacy_metadata"
    grep -q '^client_role_security|2|' <<<"$legacy_metadata"
    grep -q '^table_access|37|' <<<"$legacy_metadata"
    grep -q '^functions|17|' <<<"$legacy_metadata"
    grep -q '^function_access|34|' <<<"$legacy_metadata"
    grep -q '^triggers|7|' <<<"$legacy_metadata"
    grep -q '^column_access|277|' <<<"$legacy_metadata"
    ;;
  *) printf '%s\n' 'Usage: run_release_recovery_040.sh [synthetic|catalog]' >&2; exit 2 ;;
esac
sql "$source_db" postgres < tests/recovery_existing_rows.sql
expected=$(fingerprint "$source_db" postgres)

# Cluster roles are outside pg_dump's database archive.
dump_roles "$source_db" "$work/roles.sql"
sed '/^CREATE ROLE postgres;$/d' "$work/roles.sql" | sql "$restore_db" postgres
archive "$source_db" postgres "$work/legacy.dump"
check_stage() {
  sql "$restore_db" "$1" -At -f - < scripts/check_beta_schema_052.sql |
    python3 tests/check_recovery_stage.py "$2"
}
restore legacy_restore "$work/legacy.dump"
if [[ "${1:-synthetic}" == catalog ]]; then
  check_stage legacy_restore legacy
  test "$(sql "$restore_db" legacy_restore -At -f - < scripts/v1_catalog_fingerprint.sql)" = "$legacy_metadata"
  # Each controlled change must affect its own category, then roll back.
  check_metadata_change() {
    local category=$1 statement=$2 before after
    before=$(grep "^$category|" <<<"$legacy_metadata")
    after=$(
      { printf 'begin;\n%s;\n' "$statement"; cat scripts/v1_catalog_fingerprint.sql; printf '\nrollback;\n'; } |
        sql "$restore_db" legacy_restore -At -f - | grep "^$category|"
    )
    if [[ -z "$before" || -z "$after" || "$after" == "$before" ]]; then
      printf 'Catalog drift missed for %s\n' "$category" >&2
      return 1
    fi
  }
  check_metadata_change client_memberships 'create role fixture_parent; grant fixture_parent to anon'
  # Compare identical role names and grant counts with only an indirect option changed.
  membership_probe() {
    { printf 'begin; create role fixture_parent; create role fixture_child; grant fixture_child to authenticated; grant fixture_parent to fixture_child with %s;\n' "$1"
      cat scripts/v1_catalog_fingerprint.sql
      printf '\nrollback;\n'
    } | sql "$restore_db" legacy_restore -At -f - | grep '^client_memberships|2|'
  }
  baseline=$(membership_probe 'inherit true, set true, admin false')
  for options in 'inherit false' 'set false' 'admin true'; do
    changed=$(membership_probe "$options")
    test "$changed" != "$baseline"
  done
  check_metadata_change client_role_security 'alter role authenticated bypassrls'
  check_metadata_change client_role_security 'alter role anon login'
  check_metadata_change relation_security 'alter table public.teams force row level security'
  check_metadata_change columns 'alter table public.teams alter column name drop not null'
  check_metadata_change function_owners 'alter function public.is_team_member(uuid) owner to authenticated'
  check_metadata_change function_grant_options 'grant execute on function public.is_team_member(uuid) to authenticated with grant option'
  check_metadata_change table_grant_options 'grant select on public.teams to authenticated with grant option'
  check_metadata_change column_grant_options 'grant select(name) on public.teams to authenticated with grant option'
  test "$(sql "$restore_db" legacy_restore -At -f - < scripts/v1_catalog_fingerprint.sql)" = "$legacy_metadata"
  echo 'Catalog drift detected and rolled back in all eight categories.'
fi
test "$(fingerprint "$restore_db" legacy_restore)" = "$expected"
printf '%s\n' 'Pre-migration archive restored in a separate PostgreSQL cluster with identical existing data.'

if [[ ${1:-synthetic} == catalog && ${SAKURA_TEST_315_DRIFT:-0} == 1 ]]; then
  # Reconcile only the disposable upgrade target. Keep the rollback copy unchanged.
  sql "$restore_db" legacy_restore -c 'revoke execute on function public.update_attendance_time() from public,anon,authenticated'
  sql "$restore_db" legacy_restore -At -f - < scripts/v1_catalog_fingerprint.sql |
    grep -q '^function_access|34|1bf0bc2d5cf0ffb28f44e3ea3effb9cc048ebbc6e0d25b280cf7749a3c35ffba$'
fi
python3 tests/build_release_035_sql.py >"$work/035.sql"
sql "$restore_db" legacy_restore <"$work/035.sql"
test "$(fingerprint "$restore_db" legacy_restore)" = "$expected"
if [[ "${1:-synthetic}" == catalog ]]; then
  check_stage legacy_restore 035
  # The original catalog must agree with the fixture.
  # The upgraded database must no longer be mistaken for that starting point.
  python3 scripts/check_v1_legacy.py >"$work/legacy-check.sql"
  sql "$source_db" postgres -At -f - <"$work/legacy-check.sql" |
    python3 -c 'import json,sys; n,d=sys.stdin.read().strip().split("|"); assert n=="137" and json.loads(d)==[]'
  sql "$restore_db" legacy_restore -At -f - <"$work/legacy-check.sql" |
    python3 -c 'import json,sys; n,d=sys.stdin.read().strip().split("|"); assert ["athletes.competition_category","extra"] in json.loads(d)'
  sql "$restore_db" legacy_restore < tests/release_035_legacy_access.sql
fi
for migration in training_diary_environment season_schedule_037 athlete_development_038 training_management_039; do
  sql "$restore_db" legacy_restore <"drafts/$migration.sql"
done

if [[ "${1:-synthetic}" == catalog ]]; then
  check_stage legacy_restore 039
fi
# Exercise transaction rollback on the real 0.40 migration text.
{ sed '$d' drafts/staff_dashboard_040.sql; printf '%s\n' 'select 1/0;' 'commit;'; } >"$work/040-failure.sql"
if sql "$restore_db" legacy_restore <"$work/040-failure.sql" >"$work/040-error.log" 2>&1; then
  printf '%s\n' 'Expected injected migration failure' >&2
  exit 1
fi
grep -q 'division by zero' "$work/040-error.log" || { cat "$work/040-error.log" >&2; exit 1; }
test "$(sql "$restore_db" legacy_restore -At -c "select to_regclass('public.health_access_history_040') is null and has_column_privilege('authenticated','public.training_logs','condition','SELECT')")" = t
test "$(fingerprint "$restore_db" legacy_restore)" = "$expected"
if [[ "${1:-synthetic}" == catalog ]]; then
  check_stage legacy_restore 039
fi
sql "$restore_db" legacy_restore < drafts/staff_dashboard_040.sql
if [[ "${1:-synthetic}" == catalog ]]; then
  check_stage legacy_restore 040
  sql "$restore_db" legacy_restore < tests/recovery_v1_health_grants.sql
fi
test "$(fingerprint "$restore_db" legacy_restore)" = "$expected"
printf '%s\n' '0.35 through 0.40 migration and 0.40 rollback preserved the existing data.'

sql "$restore_db" legacy_restore < tests/recovery_040_seed.sql
protected=$(sql "$restore_db" legacy_restore -At -f - < tests/recovery_040_fingerprint.sql)
if [[ "${1:-synthetic}" == catalog ]]; then
  sql "$restore_db" legacy_restore < tests/recovery_beta_invite_seed.sql
  invite_rows="select md5(jsonb_agg(to_jsonb(i) order by id)::text) from public.team_invites i"
  invited=$(sql "$restore_db" legacy_restore -At -c "$invite_rows")
  test -n "$invited"
  expected=$(fingerprint "$restore_db" legacy_restore)
fi
archive "$restore_db" legacy_restore "$work/upgraded.dump"
# Recreate into another database and verify schema, secured rows and executable policies.
restore upgraded_restore "$work/upgraded.dump"
test "$(fingerprint "$restore_db" upgraded_restore)" = "$expected"
test "$(sql "$restore_db" upgraded_restore -At -f - < tests/recovery_040_fingerprint.sql)" = "$protected"
sql "$restore_db" upgraded_restore < tests/recovery_040_access.sql
printf '%s\n' 'Post-migration restore preserved health records, grants, consent, and access-control behavior.'

if [[ "${1:-synthetic}" == catalog ]]; then
  test "$(sql "$restore_db" upgraded_restore -At -c "$invite_rows")" = "$invited"
  if [[ ${SAKURA_TEST_315_DRIFT:-0} == 1 ]]; then
    restore prior_release_315 "$work/legacy.dump"
    check_stage prior_release_315 legacy
    test "$(fingerprint "$restore_db" prior_release_315)" = "$(fingerprint "$source_db" postgres)"
    test "$(sql "$restore_db" prior_release_315 -At -f - < scripts/v1_catalog_fingerprint.sql)" = "$legacy_metadata"
    echo 'PASS separate prior-release restore after upgrade, original rows and catalog preserved'
  fi
  rpc_state() {
    sql "$restore_db" upgraded_restore -At -f - < tests/recovery_v1_rpc_fingerprint.sql
  }
  rpc_before=$(rpc_state)
  test -n "$rpc_before"
  before_org=$(fingerprint "$restore_db" upgraded_restore)
  before_health=$(sql "$restore_db" upgraded_restore -At -f - < tests/recovery_040_fingerprint.sql)
  schema_before=$(sql "$restore_db" upgraded_restore -At -f - < scripts/check_beta_schema_052.sql)
  fixture_marker="set sakura.isolated_beta_fixture='true';"
  python3 tests/build_beta_upgrade_rehearsal_052.py >"$work/beta-rehearsal.sql"
  { printf '%s\n' "$fixture_marker"; cat "$work/beta-rehearsal.sql"; } | sql "$restore_db" upgraded_restore
  test "$(rpc_state)" = "$rpc_before"
  python3 tests/build_beta_upgrade_rehearsal_052.py --fault >"$work/beta-failure.sql"
  if { printf '%s\n' "$fixture_marker"; cat "$work/beta-failure.sql"; } | sql "$restore_db" upgraded_restore >"$work/beta-error.log" 2>&1; then
    printf '%s\n' 'Expected injected 0.52 rehearsal failure' >&2
    exit 1
  fi
  grep -q 'EXPECTED_BETA_UPGRADE_FAILURE' "$work/beta-error.log" || { cat "$work/beta-error.log" >&2; exit 1; }
  test "$(rpc_state)" = "$rpc_before"
  test "$(sql "$restore_db" upgraded_restore -At -f - < scripts/check_beta_schema_052.sql)" = "$schema_before"
  test "$(fingerprint "$restore_db" upgraded_restore)" = "$before_org"
  test "$(sql "$restore_db" upgraded_restore -At -f - < tests/recovery_040_fingerprint.sql)" = "$before_health"
  test "$(sql "$restore_db" upgraded_restore -At -c "$invite_rows")" = "$invited"
  printf '%s\n' '0.40 to 0.52 isolated atomic beta rehearsal passed: invitation use/revocation, existing rows and both rollback paths verified.'

  sql "$restore_db" upgraded_restore < drafts/organization_finance_041.sql
  sql "$restore_db" upgraded_restore < tests/organization_finance_checks.sql
  printf '%s\n' 'Club finance, cross-team access and free-course invoice deduplication verified.'
  sql "$restore_db" upgraded_restore < drafts/club_membership_042.sql
  sql "$restore_db" upgraded_restore < tests/club_membership_checks.sql
  printf "%s\n" "Trial link, duplicate submission, role isolation and revocation verified."
  sql "$restore_db" upgraded_restore < drafts/club_analytics_043.sql
  sql "$restore_db" upgraded_restore < tests/club_analytics_checks.sql
  printf "%s\n" "Club analytics, 30-day cohort and role isolation verified."
  sql "$restore_db" upgraded_restore < drafts/club_inventory_044.sql
  sql "$restore_db" upgraded_restore < tests/club_inventory_checks.sql
  printf "%s\n" "Club inventory movements, idempotency, stock bounds and isolation verified."
  sql "$restore_db" upgraded_restore < drafts/staff_operations_045.sql
  sql "$restore_db" upgraded_restore < tests/staff_operations_checks.sql
  printf "%s\n" "Staff operations, team-kind isolation and compensation privacy verified."
  sql "$restore_db" upgraded_restore < drafts/annual_reports_046.sql
  sql "$restore_db" upgraded_restore < tests/annual_report_checks.sql
  printf "%s\n" "Annual activity fiscal boundaries, cancellation and access verified."
  sql "$restore_db" upgraded_restore < drafts/school_activity_047.sql
  sql "$restore_db" upgraded_restore < tests/school_activity_checks.sql
  printf "%s\n" "School schedule overlap, rest days, fiscal boundaries and access verified."
  sql "$restore_db" upgraded_restore < drafts/competitive_team_report_048.sql
  sql "$restore_db" upgraded_restore < tests/competitive_team_report_checks.sql
  printf "%s\n" "Competitive performance report, result units, former members and access verified."
  sql "$restore_db" upgraded_restore < drafts/trip_plans_049.sql
  sql "$restore_db" upgraded_restore < tests/trip_plan_checks.sql
  printf "%s\n" "Trip plan draft, participant visibility, write restrictions and cancellation verified."
  test "$(fingerprint "$restore_db" upgraded_restore)" = "$before_org"
  test "$(sql "$restore_db" upgraded_restore -At -f - < tests/recovery_040_fingerprint.sql)" = "$before_health"
  sql "$restore_db" upgraded_restore < tests/recovery_050_seed.sql
  org_original=$(sql "$restore_db" upgraded_restore -At -f - < tests/recovery_050_fingerprint.sql)
  base_original=$(fingerprint "$restore_db" upgraded_restore)
  archive "$restore_db" upgraded_restore "$work/organization.dump"
  restore organization_restore "$work/organization.dump" "$source_db"
  test "$(sql "$source_db" organization_restore -At -f - < tests/recovery_050_fingerprint.sql)" = "$org_original"
  test "$(fingerprint "$source_db" organization_restore)" = "$base_original"
  test "$(sql "$source_db" organization_restore -At -f - < tests/recovery_040_fingerprint.sql)" = "$before_health"
  sql "$source_db" organization_restore < tests/recovery_050_access.sql
  sql "$source_db" organization_restore < tests/recovery_040_access.sql
  printf '%s\n' '0.41–0.49 records, prior data, and health and organization permissions survive an independent cluster restore.'

  sql "$source_db" organization_restore < drafts/diary_pre_fatigue_v1.sql
  sql "$source_db" organization_restore < drafts/attendance_history_v1.sql
  sql "$source_db" organization_restore < drafts/invite_expiry_v1.sql
  sql "$source_db" organization_restore < drafts/training_venue_ranking_052.sql
  for part in storage read sharing revision validation summary_settings write_internal parent_consent privacy feedback read_rpc application live_summary deadlines assignments; do
    sql "$source_db" organization_restore <"drafts/reflection_${part}_052.sql"
  done
  sql "$source_db" organization_restore < tests/recovery_052_seed.sql
  sql "$source_db" organization_restore < drafts/team_notes_052.sql
  sql "$source_db" organization_restore < drafts/team_polls_052.sql
  sql "$source_db" organization_restore < drafts/team_messages_052.sql
  sql "$source_db" organization_restore < drafts/chat_scoped_dispatch_v1.sql
  sql "$source_db" organization_restore < drafts/chat_legacy_cutover_state_v1.sql
  sql "$source_db" organization_restore < drafts/chat_team_readonly_v1.sql
  sql "$source_db" organization_restore < drafts/fee_confirmation_guard_052.sql
  sql "$source_db" organization_restore < tests/recovery_052_contact_seed.sql
  reflection_original=$(sql "$source_db" organization_restore -At -f - < tests/recovery_052_fingerprint.sql)
  archive "$source_db" organization_restore "$work/reflection.dump"
  if [[ ${SAKURA_CHECK_PRIVATE_RESTORE:-0} == 1 ]]; then
    chmod 600 "$work/reflection.dump"
    bash scripts/rehearse_backup_v1.sh "$work/reflection.dump"
    # Model the V7 owner on a separate synthetic archive in the disposable source.
    sql "$source_db" organization_restore -c "create role fixture nologin; create schema owner_probe authorization fixture;"
    archive "$source_db" organization_restore "$work/owner.dump"
    chmod 600 "$work/owner.dump"
    bash scripts/rehearse_backup_v1.sh "$work/owner.dump"
  fi
  restore reflection_restore "$work/reflection.dump"
  test "$(sql "$restore_db" reflection_restore -At -f - < tests/recovery_052_fingerprint.sql)" = "$reflection_original"
  test "$(fingerprint "$restore_db" reflection_restore)" = "$base_original"
  test "$(sql "$restore_db" reflection_restore -At -f - < tests/recovery_040_fingerprint.sql)" = "$before_health"
  test "$(sql "$restore_db" reflection_restore -At -f - < tests/recovery_050_fingerprint.sql)" = "$org_original"
  check_stage reflection_restore 052
  # Reproduce the legacy table-wide grant only in the disposable restore.
  # A table grant overrides individual column revocations. Roll it back before
  # checking the clean database again, including the full candidate ACL.
  {
    echo 'begin; grant select on public.training_logs to authenticated;'
    cat scripts/check_beta_access_052.sql
    echo 'rollback;'
    cat scripts/check_beta_access_052.sql
  } | sql "$restore_db" reflection_restore -At -f - | python3 -c '
import json, sys
blocked, clean = map(json.loads, sys.stdin)
fields = ["condition", "fatigue", "sleep_hours", "weight_kg"]
expected = [{"name": "public.training_logs." + field,
             "issue": "unexpected_client_fatigue_read_grant" if field == "fatigue"
                      else "unexpected_client_health_read_grant"} for field in fields]
if blocked != {"state": "blocked", "issues": expected}:
    sys.exit("Legacy health grant was not detected: " + str(blocked))
if clean != {"state": "candidate_access_expected", "issues": []}:
    sys.exit("Candidate privileges not restored: " + str(clean))
print("PASS legacy table grant blocked for all four health fields and rolled back")'
  test "$(sql "$restore_db" reflection_restore -At -c "$invite_rows")" = "$invited"
  sql "$restore_db" reflection_restore < tests/recovery_v1_health_grants.sql
  sql "$restore_db" reflection_restore < tests/recovery_v1_notification_hooks.sql
  sql "$restore_db" reflection_restore < tests/recovery_052_access.sql
  sql "$restore_db" reflection_restore < tests/recovery_052_contact_access.sql
  sql "$restore_db" reflection_restore < tests/recovery_v1_fee_access.sql
  sql "$restore_db" reflection_restore < tests/recovery_050_access.sql
  sql "$restore_db" reflection_restore < tests/recovery_v1_invite_expiry.sql
  sql "$restore_db" reflection_restore < tests/recovery_040_access.sql
  sql "$restore_db" reflection_restore < tests/recovery_v1_diary_fatigue.sql
  sql "$restore_db" reflection_restore < tests/recovery_v1_attendance_history.sql
  sql "$restore_db" reflection_restore < tests/recovery_v1_scoped_chat.sql
  sql "$restore_db" reflection_restore < tests/recovery_v1_legacy_team_chat.sql
  printf '%s\n' '0.52 archive restored with unchanged existing rows, protected reflections, reminders, team notes, private poll ballots and chat.'

  # Rehearsal-only: these drafts are excluded from the public staging package.
  before_exit=$(fingerprint "$restore_db" reflection_restore)
  sql "$restore_db" reflection_restore < drafts/former_athlete_exit_preview_v1.sql
  sql "$restore_db" reflection_restore < drafts/former_athlete_exit_rehearsal_v1.sql
  sql "$restore_db" reflection_restore < tests/recovery_v1_exit_guard.sql
  sql "$restore_db" reflection_restore < drafts/former_athlete_exit_ticket_rehearsal_v1.sql
  sql "$restore_db" reflection_restore < tests/recovery_v1_exit_ticket.sql
  sql "$restore_db" reflection_restore < tests/recovery_v1_graduate_credit.sql
  sql "$restore_db" reflection_restore < drafts/former_athlete_archive_v1.sql
  sql "$restore_db" reflection_restore < drafts/former_athlete_team_access_rehearsal_v1.sql
  sql "$restore_db" reflection_restore < tests/recovery_v1_exit_team_access.sql
  sql "$restore_db" reflection_restore < drafts/former_athlete_record_notice_rehearsal_v1.sql
  sql "$restore_db" reflection_restore < tests/recovery_v1_exit_attendance_fee.sql
  printf '%s\n' 'Former athletes excluded from new attendance and billing; retained records do not send new notices.'
  test "$(fingerprint "$restore_db" reflection_restore)" = "$before_exit"
  printf '%s\n' 'Graduate and withdrawal status guard verified in an isolated restored catalog.'
  printf '%s\n' 'Former-athlete shared team access verified in an isolated restored catalog.'

  # Use the untouched legacy database for the room model. Existing candidates
  # without legacy room tables must not receive this draft unconditionally.
  sql "$source_db" postgres < drafts/team_polls_052.sql
  sql "$source_db" postgres < tests/fixtures/legacy_album_v1.sql
  sql "$source_db" postgres < drafts/legacy_room_access_v1.sql
  sql "$source_db" postgres < drafts/legacy_notice_access_v1.sql
  sql "$source_db" postgres < tests/recovery_v1_notice_access.sql
  sql "$source_db" postgres < tests/recovery_v1_album_access.sql
  for cluster in "$source_db" "$restore_db"; do
    sql "$cluster" postgres -c 'create role service_role nologin'
  done
  sql "$source_db" postgres < tests/fixtures/legacy_push_v1.sql
  sql "$source_db" postgres < drafts/legacy_push_guard_v1.sql
  sql "$source_db" postgres < tests/recovery_v1_push_access.sql
  archive "$source_db" postgres "$work/legacy_rooms.dump"
  restore legacy_rooms_restore "$work/legacy_rooms.dump"
  sql "$restore_db" legacy_rooms_restore < tests/recovery_v1_push_access.sql
  sql "$restore_db" legacy_rooms_restore < tests/recovery_v1_notice_access.sql
  sql "$restore_db" legacy_rooms_restore < tests/recovery_v1_album_access.sql
  printf '%s\n' 'Room and album role checks passed before and after isolated restore.'
  # This legacy mock deliberately has room tables unlike the 0.52 restored
  # contact model above. Compose and verify only in the disposable catalog.
  for draft in team_notes_052 invite_expiry_v1 former_athlete_exit_preview_v1 former_athlete_exit_rehearsal_v1 former_athlete_team_access_rehearsal_v1; do
    sql "$restore_db" legacy_rooms_restore < "drafts/$draft.sql"
  done
  sql "$restore_db" legacy_rooms_restore < tests/recovery_v1_exit_contact_access.sql
  printf '%s\n' 'Graduate and sibling withdrawal contact and delivery gates passed in the restored legacy room fixture.'

fi
