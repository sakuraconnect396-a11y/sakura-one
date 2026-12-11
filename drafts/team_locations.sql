-- Draft only. Review helper/RLS semantics before migration.
begin;
create table public.team_locations(id uuid primary key default gen_random_uuid(),team_id uuid not null references public.teams(id) on delete cascade,name text not null check(length(btrim(name)) between 1 and 80),is_active boolean not null default true,created_at timestamptz not null default now(),unique(team_id,name),unique(team_id,id));
create table public.athlete_locations(team_id uuid not null,athlete_id uuid not null,location_id uuid not null,created_at timestamptz not null default now(),primary key(team_id,athlete_id,location_id),foreign key(team_id,athlete_id) references public.athletes(team_id,id) on delete cascade,foreign key(team_id,location_id) references public.team_locations(team_id,id) on delete cascade);
alter table public.team_locations enable row level security; alter table public.athlete_locations enable row level security;
create policy team_location_read on public.team_locations for select to authenticated using(public.is_team_member(team_id));
create policy team_location_coach_insert on public.team_locations for insert to authenticated with check(public.is_team_coach(team_id));
create policy team_location_coach_update on public.team_locations for update to authenticated using(public.is_team_coach(team_id)) with check(public.is_team_coach(team_id));
create policy athlete_location_read on public.athlete_locations for select to authenticated using(
 public.is_team_member(team_id) and (public.is_team_coach(team_id) or public.can_manage_attendance(team_id,athlete_id))
);
revoke all on public.team_locations,public.athlete_locations from public,anon,authenticated;
grant select on public.team_locations,public.athlete_locations to authenticated;
grant insert(team_id,name,is_active) on public.team_locations to authenticated;
grant update(name,is_active) on public.team_locations to authenticated;
grant insert(team_id,athlete_id,location_id) on public.athlete_locations to authenticated;
grant delete on public.athlete_locations to authenticated;
create policy athlete_location_coach_insert on public.athlete_locations for insert to authenticated with check(public.is_team_coach(team_id));
create policy athlete_location_coach_delete on public.athlete_locations for delete to authenticated using(public.is_team_coach(team_id));
create index athlete_locations_by_location on public.athlete_locations(team_id,location_id,athlete_id);
alter table public.training_logs add column location_id uuid;
alter table public.training_logs add constraint training_logs_location_fk foreign key(team_id,location_id) references public.team_locations(team_id,id);
create index training_logs_location_date on public.training_logs(team_id,location_id,log_date,athlete_id);
commit;
-- Historical records remain NULL; no automatic location inference/backfill.
-- Validate helper semantics, existing policies, grants and role access before applying.
