-- Draft migration; validate against staging.
begin;
create function public.get_training_metric_totals(p_team_id uuid,p_athlete_id uuid,p_from date,p_to date)
returns table(metric_id uuid,label text,unit text,total numeric,entries bigint)
language sql stable security invoker set search_path=''
as $$
 select m.id,m.label,m.unit,sum(v.value),count(*)
 from public.training_metric_values v
 join public.training_logs l on l.team_id=v.team_id and l.athlete_id=v.athlete_id and l.id=v.log_id
 join public.training_metric_definitions m on m.team_id=v.team_id and m.id=v.metric_id
 where v.team_id=p_team_id and v.athlete_id=p_athlete_id
 and l.log_date>=p_from and l.log_date<p_to
 and p_to>p_from and p_to-p_from<=366
 group by m.id,m.label,m.unit
 order by m.label,m.id;
$$;
revoke all on function public.get_training_metric_totals(uuid,uuid,date,date) from public,anon,authenticated;
grant execute on function public.get_training_metric_totals(uuid,uuid,date,date) to authenticated;
commit;
