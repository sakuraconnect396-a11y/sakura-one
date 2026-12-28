-- Independently authored synthetic reproduction of existing beta diary
-- consent semantics. Not a live migration, nor a reviewed catalog baseline.
create table public.diary_parent_grants(team_id uuid,athlete_id uuid,owner_id uuid,primary key(team_id,athlete_id,owner_id));
alter table public.diary_parent_grants enable row level security;
revoke all on public.diary_parent_grants from public,anon,authenticated;
create function private.fixture_diary_consent_v1(t uuid,a uuid) returns boolean
language sql stable security definer set search_path='' as $$
 select public.is_team_coach(t) or exists(
 select 1 from public.athletes x where x.team_id=t and x.id=a and
 (x.user_id=auth.uid() or (x.status='active' and exists(
 select 1 from public.diary_parent_grants g join public.parent_links p using(team_id,athlete_id)
 where g.team_id=t and g.athlete_id=a and g.owner_id=x.user_id and p.parent_user_id=auth.uid()))))
$$;
revoke all on function private.fixture_diary_consent_v1(uuid,uuid) from public,anon;
grant execute on function private.fixture_diary_consent_v1(uuid,uuid) to authenticated;
alter table public.training_logs enable row level security;
grant select(team_id,athlete_id,log_date,distance_km,id,location_id) on public.training_logs to authenticated;
create policy fixture_diary_base on public.training_logs for select to authenticated using(public.is_team_member(team_id));
create policy fixture_diary_consent_required on public.training_logs as restrictive for select to authenticated
 using(private.fixture_diary_consent_v1(team_id,athlete_id));
