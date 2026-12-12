-- Synthetic baseline, before any 0.35–0.40 migration.
alter table public.teams add column name text not null default 'Fixture team';
alter table public.parent_links add primary key(team_id,athlete_id,parent_user_id);
alter table public.training_logs add column weather text, add column fatigue integer,
 add column duration_minutes integer, add column sleep_hours numeric, add column weight_kg numeric;
grant select(weather,fatigue,duration_minutes,sleep_hours,weight_kg),update(duration_minutes) on public.training_logs to authenticated;
alter table public.team_events
 add column title text not null default 'Fixture event',add column location text,add column notes text,
 add column start_time time,add column end_time time,add column end_date date;
alter table public.event_attendance add column reason text;
alter table public.competition_records add column wind numeric,add column competition_name text not null default 'Fixture meet',add column created_by uuid;
alter table public.notifications enable row level security;
grant select on public.notifications to authenticated;
create policy recovery_notification_owner on public.notifications for select to authenticated
 using(user_id=auth.uid() and public.is_team_member(team_id));
insert into auth.users(id) values ('10000000-0000-0000-0000-000000000006');
