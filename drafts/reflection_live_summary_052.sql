-- Isolated development only. No diary text, health values, or raw coach/parent access.
begin;
create function public.reflection_summary_052(p_team uuid,p_athlete uuid,p_period text,p_target text)
returns jsonb language plpgsql stable security invoker set search_path='' as $$
declare
 start_day date; end_day date; event_id uuid;
 chosen text[]; config jsonb; result jsonb:='{}'::jsonb;
 sessions bigint; days bigint; meters numeric; minutes bigint;
 result_rows jsonb; result_count bigint; pb_count bigint;
begin
 if auth.uid() is null or private.development_self_038(p_team,p_athlete) is not true then
  raise exception 'Access denied' using errcode='42501';
 end if;
 if p_period='monthly' and p_target ~ '^[1-9][0-9]{3}-(0[1-9]|1[0-2])$' then
  start_day:=make_date(split_part(p_target,'-',1)::int,split_part(p_target,'-',2)::int,1);
  end_day:=(start_day+interval '1 month - 1 day')::date;
 elsif p_period='annual' and p_target ~ '^[1-9][0-9]{3}$' then
  start_day:=make_date(p_target::int,4,1);
  end_day:=(start_day+interval '1 year - 1 day')::date;
 elsif p_period in ('competition','camp') and p_target ~ '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$' then
  event_id:=p_target::uuid;
  select e.event_date,greatest(e.event_date,e.end_date) into start_day,end_day from public.team_events e
  where e.team_id=p_team and e.id=event_id and e.event_type=p_period and not e.cancelled
    and exists(select 1 from public.event_attendance a where a.team_id=p_team and a.event_id=e.id and a.athlete_id=p_athlete);
  if not found then raise exception 'Event unavailable' using errcode='42501'; end if;
 else
  raise exception 'Invalid target' using errcode='22023';
 end if;

 -- The original template governs old records even after team settings change.
 select t.summary_metrics into chosen from public.reflection_records_052 r
 join public.reflection_templates_052 t on t.team_id=r.team_id and t.id=r.template_id
 where r.team_id=p_team and r.athlete_id=p_athlete and r.period=p_period and r.target_key=p_target;
 if not found then
  config:=public.reflection_template_current_052(p_team,p_athlete,p_period);
  if config is null then return result; end if;
  select array(select jsonb_array_elements_text(config->'metrics')) into chosen;
 end if;
 if chosen && array['sessionCount','trainingDays','distanceMeters','durationMinutes']::text[] then
  select count(*),count(distinct l.log_date),sum(l.distance_km)*1000,sum(l.duration_minutes)
  into sessions,days,meters,minutes from public.training_logs l
  where l.team_id=p_team and l.athlete_id=p_athlete and l.log_date between start_day and end_day
   and l.session_kind is distinct from 'rest';
  if 'sessionCount'=any(chosen) then result:=result||jsonb_build_object('sessionCount',sessions); end if;
  if 'trainingDays'=any(chosen) then result:=result||jsonb_build_object('trainingDays',days); end if;
  if 'distanceMeters'=any(chosen) then result:=result||jsonb_build_object('distanceMeters',meters); end if;
  if 'durationMinutes'=any(chosen) then result:=result||jsonb_build_object('durationMinutes',minutes); end if;
 end if;
 if 'competitionResults'=any(chosen) then
  with marks as (
   select c.id,c.competition_date,c.event,c.result_value,c.result_unit,
    count(*) over() as total
    from public.competition_records c where c.team_id=p_team and c.athlete_id=p_athlete
    and c.competition_date between start_day and end_day and c.official and c.approval_status='approved'
    order by c.competition_date desc,c.id limit 30
  )
  select coalesce(jsonb_agg(jsonb_build_object('date',m.competition_date,'event',m.event,
   'value',m.result_value,'unit',m.result_unit) order by m.competition_date desc,m.id),'[]'::jsonb),coalesce(max(m.total),0)
  into result_rows,result_count from marks m;
  result:=result||jsonb_build_object('competitionResults',result_rows,'competitionResultCount',result_count);
 end if;
 if 'personalBestCount'=any(chosen) then
  with best_per_day as (
   select c.competition_date,c.event,c.result_unit,
    min(case when c.result_unit='seconds' then c.result_value else -c.result_value end) as best
   from public.competition_records c where c.team_id=p_team and c.athlete_id=p_athlete
    and c.competition_date<=end_day and c.official and c.approval_status='approved'
    and (c.wind is null or c.wind<=2) and c.result_value>0 and c.result_unit in ('seconds','meters','points')
   group by c.competition_date,c.event,c.result_unit
  ), best_history as (
   select b.*,min(b.best) over(partition by b.event,b.result_unit order by b.competition_date
    rows between unbounded preceding and 1 preceding) as earlier_best
   from best_per_day b
  )
  select count(*) into pb_count from best_history b
  where b.competition_date>=start_day and b.earlier_best is not null and b.best<b.earlier_best;
  result:=result||jsonb_build_object('personalBestCount',pb_count);
 end if;
 return result;
end $$;
revoke all on function public.reflection_summary_052(uuid,uuid,text,text) from public,anon,authenticated;
grant execute on function public.reflection_summary_052(uuid,uuid,text,text) to authenticated;
commit;
