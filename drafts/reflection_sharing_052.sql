-- Draft; apply after storage and read drafts in isolated tests only.
begin;
create table public.reflection_coach_assignments_052 (
 team_id uuid not null, athlete_id uuid not null,
 coach_id uuid not null references auth.users(id) on delete cascade,
 primary key(team_id,athlete_id,coach_id),
 foreign key(team_id,athlete_id) references public.athletes(team_id,id)
);
alter table public.reflection_coach_assignments_052 enable row level security;
revoke all on public.reflection_coach_assignments_052 from public,anon,authenticated;
grant select on public.reflection_coach_assignments_052 to authenticated;
create policy reflection_assignment_self_052 on public.reflection_coach_assignments_052
 for select to authenticated using(coach_id=auth.uid() and public.is_team_coach(team_id));
create policy reflection_coach_read_052 on public.reflection_records_052
 for select to authenticated using(status in ('submitted','memo') and public.is_team_coach(team_id)
 and exists(select 1 from public.reflection_coach_assignments_052 s
 where s.team_id=reflection_records_052.team_id and s.athlete_id=reflection_records_052.athlete_id and s.coach_id=auth.uid())
 and exists(select 1 from public.athletes a where a.team_id=reflection_records_052.team_id and a.id=reflection_records_052.athlete_id and a.status='active'));
alter table public.reflection_records_052 add column parent_shared boolean not null default false;
-- Parent read and sharing mutations remain denied until exact parent-link and consent rules are verified.
-- Assignment mutations remain privileged until administrator authorization is verified.
commit;
