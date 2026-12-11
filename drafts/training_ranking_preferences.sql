-- Draft: isolated testing required before deployment.
begin;
create table public.training_ranking_preferences (
 team_id uuid not null,
 athlete_id uuid not null,
 user_id uuid not null default auth.uid(),
 visibility text not null default 'excluded' check (visibility in ('named','anonymous','excluded')),
 primary key(team_id,athlete_id,user_id),
 foreign key(team_id,athlete_id) references public.athletes(team_id,id)

);
-- Membership is keyed by (team_id,user_id,role) in production.
-- Reset consent on role removal/change, even when another role remains.
create schema if not exists private;
create function private.reset_ranking_consent_on_membership_change()
returns trigger language plpgsql security definer set search_path='' as $$
begin
 delete from public.training_ranking_preferences where team_id=old.team_id and user_id=old.user_id;
 return old;
end $$;
revoke all on function private.reset_ranking_consent_on_membership_change() from public,anon,authenticated;
create trigger ranking_consent_membership_delete after delete on public.team_members
for each row execute function private.reset_ranking_consent_on_membership_change();
create trigger ranking_consent_membership_update after update on public.team_members
for each row when (old.team_id is distinct from new.team_id or old.user_id is distinct from new.user_id or old.role is distinct from new.role)
execute function private.reset_ranking_consent_on_membership_change();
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
