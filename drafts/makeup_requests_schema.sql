-- Draft migration: review and test in isolated database before production.
begin;
create table public.makeup_requests (
 id uuid primary key default gen_random_uuid(),
 team_id uuid not null,
 athlete_id uuid not null,
 source_event_id uuid not null,
 target_event_id uuid not null,
 status text not null default 'pending' check(status in ('pending','approved','rejected')),
 requested_by uuid not null references auth.users(id),
 requested_at timestamptz not null default now(),
 decided_by uuid references auth.users(id),
 decided_at timestamptz,
 check(source_event_id <> target_event_id),
 check((status='pending' and decided_by is null and decided_at is null) or (status<>'pending' and decided_by is not null and decided_at is not null)),
 foreign key(team_id,athlete_id) references public.athletes(team_id,id),
 foreign key(team_id,source_event_id) references public.team_events(team_id,id),
 foreign key(team_id,target_event_id) references public.team_events(team_id,id)
);
create unique index makeup_one_active_source on public.makeup_requests(team_id,athlete_id,source_event_id) where status in ('pending','approved');
create unique index makeup_one_active_target on public.makeup_requests(team_id,athlete_id,target_event_id) where status in ('pending','approved');
alter table public.makeup_requests enable row level security;
revoke all on public.makeup_requests from public,anon,authenticated;
grant select on public.makeup_requests to authenticated;
create policy makeup_read on public.makeup_requests for select to authenticated using (public.is_team_coach(team_id) or public.can_manage_attendance(team_id,athlete_id));
-- No direct client writes. Validated request/decision RPCs and notification
-- insertion must be added and tested before enabling the feature.
commit;
