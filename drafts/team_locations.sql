-- Location model and scoped distance ranking: draft only; review against current RLS/helpers before migration.
begin;
create table public.team_locations(
 id uuid primary key default gen_random_uuid(),
 team_id uuid not null references public.teams(id) on delete cascade,
 name text not null check(length(btrim(name)) between 1 and 80),
 is_active boolean not null default true,
 created_at timestamptz not null default now(),
 unique(team_id,name),
 unique(team_id,id)
);
create table public.athlete_locations(
 team_id uuid not null,
 athlete_id uuid not null,
 location_id uuid not null,
 created_at timestamptz not null default now(),
 primary key(team_id,athlete_id,location_id),
 foreign key(team_id,athlete_id) references public.athletes(team_id,id) on delete cascade,
 foreign key(team_id,location_id) references public.team_locations(team_id,id) on delete cascade
);
alter table public.team_locations enable row level security;
alter table public.athlete_locations enable row level security;
create policy team_location_read on public.team_locations for select to authenticated using(public.is_team_member(team_id));
create policy team_location_coach_manage on public.team_locations for all to authenticated using(public.is_team_coach(team_id)) with check(public.is_team_coach(team_id));
create policy athlete_location_read on public.athlete_locations for select to authenticated using(public.is_team_member(team_id));
create policy athlete_location_coach_manage on public.athlete_locations for all to authenticated using(public.is_team_coach(team_id)) with check(public.is_team_coach(team_id));
alter table public.training_logs add column location_id uuid;
alter table public.training_logs add constraint training_logs_location_fk foreign key(team_id,location_id) references public.team_locations(team_id,id);
create index athlete_locations_by_location on public.athlete_locations(team_id,location_id,athlete_id);
create index training_logs_location_date on public.training_logs(team_id,location_id,log_date,athlete_id);
commit;
-- Backfill must be planned: legacy logs remain location_id NULL and are excluded from location-specific totals.
-- All-team totals include legacy logs. Athlete multi-location membership must not duplicate an athlete's records.
