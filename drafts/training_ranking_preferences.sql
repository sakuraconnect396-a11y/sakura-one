-- Draft: isolated testing required before deployment.
begin;
create table public.training_ranking_preferences (
 team_id uuid not null,
 athlete_id uuid not null,
 user_id uuid not null default auth.uid(),
 visibility text not null default 'excluded' check (visibility in ('named','anonymous','excluded')),
 primary key(team_id,athlete_id,user_id),
 foreign key(team_id,athlete_id) references public.athletes(team_id,id),
 foreign key(team_id,user_id) references public.team_members(team_id,user_id) on delete cascade
);
alter table public.training_ranking_preferences enable row level security;
revoke all on public.training_ranking_preferences from public,anon,authenticated;
grant select,insert on public.training_ranking_preferences to authenticated;
grant update(visibility) on public.training_ranking_preferences to authenticated;
create policy own_ranking_read on public.training_ranking_preferences for select to authenticated using (user_id=auth.uid() and public.can_manage_attendance(team_id,athlete_id));
create policy own_ranking_insert on public.training_ranking_preferences for insert to authenticated with check (user_id=auth.uid() and public.can_manage_attendance(team_id,athlete_id));
create policy own_ranking_update on public.training_ranking_preferences for update to authenticated using (user_id=auth.uid() and public.can_manage_attendance(team_id,athlete_id)) with check (user_id=auth.uid() and public.can_manage_attendance(team_id,athlete_id));
commit;
-- No shared ranking endpoint yet. Before release, verify helper semantics,
-- resolve guardian consent and missing preferences conservatively,
-- enforce anonymity and exclusion server-side, and test revoked access.
