-- Read-only API candidate with validated sessions. No exit mutation/role changes.
-- Candidate only. This read path grants no team role, membership or paid entitlement.
create function private.former_athlete_archive_v1(
 p_kind text, p_team uuid, p_athlete uuid, p_before_date date, p_before_id uuid
) returns jsonb language plpgsql stable security definer set search_path='' as $$
declare
 actor uuid := private.historical_record_actor_v1();
 result jsonb;
begin
 if actor is null then
  raise exception 'Archive unavailable' using errcode='42501';
 end if;

 if p_kind='profiles' then
  if p_team is not null or p_athlete is not null or p_before_date is not null then
   raise exception 'Invalid archive request' using errcode='22023';
  end if;
  select coalesce(jsonb_agg(to_jsonb(page) order by page.athlete_id desc),'[]'::jsonb) into result
  from (
   select a.id as athlete_id,a.team_id,t.name as team_name,a.status
   from public.athletes a join public.teams t on t.id=a.team_id
   where a.user_id=actor and a.status in ('graduated','withdrawn')
     and (p_before_id is null or a.id<p_before_id)
   order by a.id desc limit 51
  ) page;
  return result;
 end if;

 if p_kind is null or p_kind not in ('diary','competition','pb') or p_team is null or p_athlete is null
   or (p_before_date is null) <> (p_before_id is null) then
  raise exception 'Invalid archive request' using errcode='22023';
 end if;

 if not exists(select 1 from public.athletes a
   where a.team_id=p_team and a.id=p_athlete and a.user_id=actor and a.status in ('graduated','withdrawn')) then
  -- Identical error for unknown, active, another team, or another person's archive.
  raise exception 'Archive unavailable' using errcode='42501';
 end if;

 if p_kind='diary' then
  select coalesce(jsonb_agg(to_jsonb(page) order by page.record_date desc,page.id desc),'[]'::jsonb) into result
  from (
   select l.id,l.log_date as record_date,l.detail,l.distance_km,l.duration_minutes
   from public.training_logs l
   where l.team_id=p_team and l.athlete_id=p_athlete
     and (p_before_date is null or (l.log_date,l.id)<(p_before_date,p_before_id))
   order by l.log_date desc,l.id desc limit 51
  ) page;
 elsif p_kind='pb' then
  -- Choose the winner per exact event/unit before paging. Other history remains visible
  -- under competition; a reference result or excess tailwind does not become a PB.
  with best as (
   select distinct on (r.event,r.result_unit) r.id,r.competition_date as record_date,
    r.competition_name,r.event,r.result_value,r.result_unit,r.wind,r.official
   from public.competition_records r
   where r.team_id=p_team and r.athlete_id=p_athlete and r.approval_status='approved' and r.official
    and r.result_unit in ('seconds','meters','points') and r.result_value>0 and r.result_value<=1000000
    and (r.wind is null or r.wind<=2)
   order by r.event,r.result_unit,
    case when r.result_unit='seconds' then r.result_value else -r.result_value end,
    r.competition_date,r.id
  ), page as (
   select * from best where p_before_date is null or (record_date,id)<(p_before_date,p_before_id)
   order by record_date desc,id desc limit 51
  )
  select coalesce(jsonb_agg(to_jsonb(page) order by page.record_date desc,page.id desc),'[]'::jsonb) into result from page;
 else
  select coalesce(jsonb_agg(to_jsonb(page) order by page.record_date desc,page.id desc),'[]'::jsonb) into result
  from (
   select r.id,r.competition_date as record_date,r.competition_name,r.event,r.result_value,r.result_unit,r.wind,r.official
   from public.competition_records r
   where r.team_id=p_team and r.athlete_id=p_athlete and r.approval_status='approved'
     and (p_before_date is null or (r.competition_date,r.id)<(p_before_date,p_before_id))
   order by r.competition_date desc,r.id desc limit 51
  ) page;
 end if;
 return result;
end $$;

revoke all on function private.former_athlete_archive_v1(text,uuid,uuid,date,uuid) from public,anon,authenticated;
grant execute on function private.former_athlete_archive_v1(text,uuid,uuid,date,uuid) to authenticated;

-- Narrow API wrapper. The privileged implementation stays out of exposed schemas.
create function public.former_athlete_archive_v1(
 p_kind text, p_team uuid default null, p_athlete uuid default null,
 p_before_date date default null, p_before_id uuid default null
) returns jsonb language sql stable security invoker set search_path='' as $$
 select private.former_athlete_archive_v1(p_kind,p_team,p_athlete,p_before_date,p_before_id)
$$;
revoke all on function public.former_athlete_archive_v1(text,uuid,uuid,date,uuid) from public,anon,authenticated;
grant execute on function public.former_athlete_archive_v1(text,uuid,uuid,date,uuid) to authenticated;

-- Candidate only. Inspect the affected links, not the underlying people or records.
create function private.former_athlete_exit_preview_v1(p_team uuid,p_athlete uuid,p_status text)
returns jsonb language plpgsql stable security definer set search_path='' as $$
declare
 target public.athletes%rowtype;
 result jsonb;
begin
 if private.historical_record_actor_v1() is null or not public.is_team_coach(p_team) then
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
  select p.parent_user_id, exists(select from public.team_members m where m.team_id=p.team_id and m.user_id=p.parent_user_id and m.role='parent') as has_parent_role,
   exists(select 1 from public.parent_links sibling join public.athletes a
     on a.team_id=sibling.team_id and a.id=sibling.athlete_id
    where sibling.team_id=p_team and sibling.athlete_id<>p_athlete
      and sibling.parent_user_id=p.parent_user_id and a.status in ('active','paused')) as has_sibling
  from public.parent_links p
  where p.team_id=p_team and p.athlete_id=p_athlete
 )
 select jsonb_build_object(
  'current_status',target.status,
  'requested_status',p_status,
  'athlete_has_account',target.user_id is not null,
  'guardian_links',count(*),
  'guardians_with_other_enrolled_athletes',count(*) filter(where has_sibling),
  'parent_team_memberships_without_other_enrolled_athletes',count(*) filter(where has_parent_role and not has_sibling),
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
