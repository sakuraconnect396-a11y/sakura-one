#!/usr/bin/env bash
# Requires PG17 tools, Node and Python 3. The cluster accepts Unix socket connections only.
set -euo pipefail
cd "$(dirname "$0")/.."
dir=$(mktemp -d /tmp/sakura-joint-XXXXXXXX)
export PGHOST="$dir" PGPORT=55579 PGUSER=postgres PGDATABASE=postgres
unset PGSERVICE PGSERVICEFILE PGOPTIONS PGHOSTADDR
initdb -D "$dir/db" -U postgres -A trust --no-locale -E UTF8 >/dev/null
pg_ctl -D "$dir/db" -l "$dir/server.log" -o "-k $dir -h '' -p $PGPORT" -w start
trap 'pg_ctl -D "$dir/db" -m fast -w stop' EXIT
sql() { psql -Xq -v ON_ERROR_STOP=1 "$@"; }
# Reuse schema, replacing the registration stub before installing the practice trigger.
sed '/create function public.register_event_athletes/d' tests/joint_fixture_269.sql > "$dir/base.sql"
(cd tests && sql < "$dir/base.sql")
sql <<'SQL'
create schema if not exists private;
create table teams(id uuid primary key);
alter table athletes add name text;
alter table team_events add calendar_closure boolean default false;
alter table team_locations add practice_days int;
alter table parent_links enable row level security;
alter table notifications enable row level security;
grant select on notifications to authenticated;
create policy inbox on notifications for select using(user_id=auth.uid());
alter table event_attendance add related_event_id uuid;
create table practice_week_090(team_id uuid,athlete_id uuid,days int);
create table practice_absence_090(team_id uuid,athlete_id uuid,practice_date date);
create table training_team_settings(team_id uuid,team_kind text);
\i tests/calendar_314_beta_functions.sql
\i drafts/attendance_history_v1.sql
\i drafts/annual_reports_046.sql
\i drafts/school_activity_047.sql
create function public.update_attendance_time() returns trigger language plpgsql as $$begin return new; end$$;
create function private.prevent_duplicate_team_event_037() returns trigger language plpgsql as $$begin return new; end$$;
create trigger attendance_time_update before update on event_attendance for each row execute function update_attendance_time();
create trigger prevent_duplicate_team_event_037 before insert or update on team_events for each row execute function private.prevent_duplicate_team_event_037();
create trigger notify_team_event_change after insert or update on team_events for each row execute function notify_team_event();
create trigger notify_attendance_update after update on event_attendance for each row execute function notify_attendance_change();
grant usage on schema private to authenticated;
SQL
sed -n '/^create function private.trip_event_available_049/,/^grant execute on function private.trip_event_available_049/p' drafts/trip_plans_049.sql | sql
python3 scripts/calendar_314_review.py > "$dir/candidate.sql"
export PGOPTIONS='-c sakura.isolated_joint_test=yes'
sql -f "$dir/candidate.sql"
sed '/^set role authenticated/,$d' tests/calendar_314.sql | sql
sql -At -f tests/calendar_314_compat.sql > "$dir/counts"
node tests/calendar_314_counts.cjs "$dir/counts"
