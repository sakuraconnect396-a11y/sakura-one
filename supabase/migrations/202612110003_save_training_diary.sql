-- Draft migration; test against staging before deployment.
begin;
create function public.create_training_diary(
 p_team_id uuid, p_athlete_id uuid, p_log_date date,
 p_detail text, p_metrics jsonb default '{}'::jsonb
) returns uuid
language plpgsql security invoker set search_path = ''
as $$
declare
 v_log_id uuid;
 v_metric record;
begin
 if auth.uid() is null then raise exception 'Authentication required'; end if;
 if p_log_date is null or p_detail is null or char_length(btrim(p_detail)) not between 1 and 20000 then
   raise exception 'Invalid diary content';
 end if;
 if p_metrics is null or jsonb_typeof(p_metrics) <> 'object' then raise exception 'Invalid metrics'; end if;
 if (select count(*) from jsonb_each(p_metrics)) > 100 then raise exception 'Too many metrics'; end if;
 insert into public.training_logs(team_id,athlete_id,log_date,detail)
 values(p_team_id,p_athlete_id,p_log_date,btrim(p_detail))
 returning id into v_log_id;
 for v_metric in select key,value from jsonb_each(p_metrics) loop
   if jsonb_typeof(v_metric.value) <> 'number' then raise exception 'Metric must be numeric'; end if;
   if (v_metric.value::text)::numeric < 0 then raise exception 'Negative metric'; end if;
   insert into public.training_metric_values(team_id,athlete_id,log_id,metric_id,value)
   values(p_team_id,p_athlete_id,v_log_id,v_metric.key::uuid,(v_metric.value::text)::numeric);
 end loop;
 return v_log_id;
end;
$$;
revoke all on function public.create_training_diary(uuid,uuid,date,text,jsonb) from public,anon,authenticated;
grant execute on function public.create_training_diary(uuid,uuid,date,text,jsonb) to authenticated;
commit;
