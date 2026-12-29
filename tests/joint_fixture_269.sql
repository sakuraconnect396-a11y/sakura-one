-- Fresh local test DB only. No service endpoints, no real accounts.
\ir makeup_fixture.sql
create table auth.sessions(id uuid primary key,user_id uuid,not_after timestamptz);
create function auth.jwt() returns jsonb language sql stable as $$select current_setting('request.jwt.claims',true)::jsonb$$;
alter table public.team_events add title text, add end_date date, add start_time time, add end_time time, add location text, add notes text, add calendar_location_id uuid;
alter table public.event_attendance add reason text,add updated_at timestamptz default now();
create table public.team_locations(team_id uuid,id uuid,is_active boolean);
create table public.athlete_locations(team_id uuid,athlete_id uuid,location_id uuid);
create function public.register_event_athletes(uuid,uuid,uuid[]) returns void language plpgsql as $$begin raise exception 'unexpected site auto-registration';end$$;
\ir ../drafts/makeup_requests_schema.sql
\ir ../drafts/makeup_request_submit.sql
\ir ../drafts/makeup_request_decide.sql
\ir ../drafts/practice_roster_v1.sql
alter table public.team_events enable row level security;
alter table public.event_attendance enable row level security;
grant select on public.team_events,public.event_attendance to authenticated;
grant update(status,reason) on public.event_attendance to authenticated;
create policy base_events on public.team_events for select to authenticated using(true);
create policy base_rows on public.event_attendance for select to authenticated using(true);
create policy base_change on public.event_attendance for update to authenticated using(public.can_manage_attendance(team_id,athlete_id));
