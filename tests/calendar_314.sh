#!/usr/bin/env bash
# Requires PG17 tools and Python 3. The cluster accepts Unix socket connections only.
set -euo pipefail
cd "$(dirname "$0")/.."
dir=$(mktemp -d /tmp/sakura-joint-XXXXXXXX)
export PGHOST="$dir" PGPORT=55579 PGUSER=postgres PGDATABASE=postgres
unset PGSERVICE PGSERVICEFILE PGOPTIONS PGHOSTADDR
initdb -D "$dir/db" -U postgres -A trust --no-locale -E UTF8 >/dev/null
pg_ctl -D "$dir/db" -l "$dir/server.log" -o "-k $dir -h '' -p $PGPORT" -w start
trap 'pg_ctl -D "$dir/db" -m fast -w stop' EXIT
sql() { psql -Xq -v ON_ERROR_STOP=1 "$@"; }
sql -f tests/joint_fixture_269.sql
sql <<'SQL'
create table public.teams(id uuid primary key);
alter table public.athletes add name text;
alter table public.parent_links enable row level security;
alter table public.notifications enable row level security;
grant select on public.notifications to authenticated;
create policy inbox on public.notifications for select using(user_id=auth.uid());
alter table public.event_attendance add related_event_id uuid;
SQL
python3 scripts/calendar_314_review.py > "$dir/candidate.sql"
export PGOPTIONS='-c sakura.isolated_joint_test=yes'
reject() {
 if sql -f "$dir/candidate.sql" 2>"$dir/error"; then exit 1; fi
 grep -F "$1" "$dir/error" || { cat "$dir/error"; exit 1; }
}
sql -c 'create trigger notify_team_event_change after insert on team_events for each row execute function practice_roster_v1()'
reject 'unreviewed calendar dependencies'
sql -c 'drop trigger notify_team_event_change on team_events'
sql <<'SQL'
-- Shape only. No beta function bodies or external services.
create schema if not exists private;
create function private.log_attendance_history_v1() returns trigger language plpgsql as $$begin return new; end$$;
create function public.update_attendance_time() returns trigger language plpgsql as $$begin return new; end$$;
create function private.prevent_duplicate_team_event_037() returns trigger language plpgsql as $$begin return new; end$$;
create trigger attendance_history_v1 after update of status,reason on event_attendance for each row execute function private.log_attendance_history_v1();
create trigger attendance_time_update before update on event_attendance for each row execute function public.update_attendance_time();
create trigger prevent_duplicate_team_event_037 before insert or update on team_events for each row execute function private.prevent_duplicate_team_event_037();
create table local_delivery314(kind text);
create function notify_team_event() returns trigger language plpgsql security definer as $$
begin insert into public.local_delivery314 values('event'); return new; end$$;
create function notify_attendance_change() returns trigger language plpgsql security definer as $$
begin insert into public.local_delivery314 values('attendance'); return new; end$$;
create trigger notify_team_event_change after insert or update on team_events for each row execute function notify_team_event();
create trigger notify_attendance_update after update on event_attendance for each row execute function notify_attendance_change();
SQL
sed -i '/^commit;$/i select 1/0;' "$dir/candidate.sql"
reject 'division by zero'
python3 scripts/calendar_314_review.py > "$dir/candidate.sql"
sql -f "$dir/candidate.sql"
sql -f tests/calendar_314.sql
