-- Isolated verification only. Requires the 0.35 venue and training metric schema.
begin;
create function public.preview_training_venue_ranking_052(
 p_team_id uuid,p_metric_id uuid,p_athlete_ids uuid[],p_from date,p_to date,p_location_id uuid)
returns table(athlete_id uuid,athlete_name text,total numeric,"position" bigint)
language plpgsql stable security invoker set search_path='' as $$
begin
 if auth.uid() is null or public.is_team_coach(p_team_id) is not true then
  raise exception 'Access denied' using errcode='42501';
 end if;
 if p_from is null or p_to is null or not isfinite(p_from) or not isfinite(p_to)
  or p_to-p_from not between 1 and 366 or coalesce(cardinality(p_athlete_ids),0) not between 1 and 1000
  or not exists(select 1 from public.team_locations o where o.team_id=p_team_id and o.id=p_location_id) then
  raise exception 'Invalid venue ranking filters' using errcode='22023';
 end if;
 return query
 select a.id,a.name,sum(v.value),dense_rank() over(order by sum(v.value) desc)
 from public.training_metric_values v join public.training_logs l
    on l.team_id=v.team_id and l.athlete_id=v.athlete_id and l.id=v.log_id
 join public.athletes a on a.team_id=v.team_id and a.id=v.athlete_id
 where v.team_id=p_team_id and v.metric_id=p_metric_id and a.id=any(p_athlete_ids)
  and a.status='active' and l.location_id=p_location_id and l.log_date>=p_from and l.log_date<p_to
 group by a.id,a.name order by sum(v.value) desc,a.id;
end $$;
revoke all on function public.preview_training_venue_ranking_052(uuid,uuid,uuid[],date,date,uuid) from public,anon,authenticated;
grant execute on function public.preview_training_venue_ranking_052(uuid,uuid,uuid[],date,date,uuid) to authenticated;
commit;
