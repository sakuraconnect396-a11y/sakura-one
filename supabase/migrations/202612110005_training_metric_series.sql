begin;
create function public.get_training_metric_series(p_team_id uuid,p_athlete_id uuid,p_metric_id uuid,p_from date,p_to date)
returns table(log_date date,total numeric)
language sql stable security invoker set search_path=''
as $$
 select l.log_date,sum(v.value)
 from public.training_metric_values v join public.training_logs l
 on l.team_id=v.team_id and l.athlete_id=v.athlete_id and l.id=v.log_id
 where v.team_id=p_team_id and v.athlete_id=p_athlete_id and v.metric_id=p_metric_id
 and l.log_date>=p_from and l.log_date<p_to and p_to-p_from between 1 and 366
 group by l.log_date order by l.log_date;
$$;
create function public.preview_training_metric_ranking(p_team_id uuid,p_metric_id uuid,p_athlete_ids uuid[],p_from date,p_to date)
returns table(athlete_id uuid,athlete_name text,total numeric,"position" bigint)
language sql stable security invoker set search_path=''
as $$
 select a.id,a.name,sum(v.value),dense_rank() over(order by sum(v.value) desc)
 from public.training_metric_values v
 join public.training_logs l on l.team_id=v.team_id and l.athlete_id=v.athlete_id and l.id=v.log_id
 join public.athletes a on a.team_id=v.team_id and a.id=v.athlete_id
 where public.is_team_coach(p_team_id) and v.team_id=p_team_id and v.metric_id=p_metric_id
 and a.id=any(p_athlete_ids) and a.status='active'
 and l.log_date>=p_from and l.log_date<p_to and p_to-p_from between 1 and 366
 group by a.id,a.name order by sum(v.value) desc,a.id;
$$;
revoke all on function public.get_training_metric_series(uuid,uuid,uuid,date,date) from public,anon,authenticated;
revoke all on function public.preview_training_metric_ranking(uuid,uuid,uuid[],date,date) from public,anon,authenticated;
grant execute on function public.get_training_metric_series(uuid,uuid,uuid,date,date) to authenticated;
grant execute on function public.preview_training_metric_ranking(uuid,uuid,uuid[],date,date) to authenticated;
commit;
