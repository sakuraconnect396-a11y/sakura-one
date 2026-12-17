begin;

-- Candidate only. Inspect the affected links, not the underlying people or records.
create function private.former_athlete_exit_preview_v1(p_team uuid,p_athlete uuid,p_status text)
returns jsonb language plpgsql stable security definer set search_path='' as $$
declare
 target public.athletes%rowtype;
 result jsonb;
begin
 if auth.uid() is null or not public.is_team_coach(p_team) then
  raise exception 'Exit preview unavailable' using errcode='42501';
 end if;
 select a.* into target from public.athletes a where a.team_id=p_team and a.id=p_athlete;
 if not found then
  raise exception 'Exit preview unavailable' using errcode='42501';
 end if;
 if p_status is null or p_status not in ('graduated','withdrawn') then
  raise exception 'Invalid exit status' using errcode='22023';
 end if;
 if target.status not in ('active','paused') then
  raise exception 'Athlete is no longer enrolled' using errcode='55000';
 end if;
 with guardians as (
  select p.parent_user_id,m.role,
   exists(select 1 from public.parent_links sibling join public.athletes a
     on a.team_id=sibling.team_id and a.id=sibling.athlete_id
    where sibling.team_id=p_team and sibling.athlete_id<>p_athlete
      and sibling.parent_user_id=p.parent_user_id and a.status in ('active','paused')) as has_sibling
  from public.parent_links p left join public.team_members m
   on m.team_id=p.team_id and m.user_id=p.parent_user_id
  where p.team_id=p_team and p.athlete_id=p_athlete
 )
 select jsonb_build_object(
  'current_status',target.status,
  'requested_status',p_status,
  'athlete_has_account',target.user_id is not null,
  'guardian_links',count(*),
  'guardians_with_other_enrolled_athletes',count(*) filter(where has_sibling),
  'parent_team_memberships_without_other_enrolled_athletes',count(*) filter(where role='parent' and not has_sibling),
  'pending_invites',(select count(*) from public.team_invites i where i.team_id=p_team and i.athlete_id=p_athlete
     and i.used_at is null and i.revoked_at is null and i.expires_at>statement_timestamp())
 ) into result from guardians;
 return result;
end $$;
revoke all on function private.former_athlete_exit_preview_v1(uuid,uuid,text) from public,anon,authenticated;
grant execute on function private.former_athlete_exit_preview_v1(uuid,uuid,text) to authenticated;
create function public.former_athlete_exit_preview_v1(p_team uuid,p_athlete uuid,p_status text)
returns jsonb language sql stable security invoker set search_path='' as $$
 select private.former_athlete_exit_preview_v1(p_team,p_athlete,p_status)
$$;
revoke all on function public.former_athlete_exit_preview_v1(uuid,uuid,text) from public,anon,authenticated;
grant execute on function public.former_athlete_exit_preview_v1(uuid,uuid,text) to authenticated;

commit;
