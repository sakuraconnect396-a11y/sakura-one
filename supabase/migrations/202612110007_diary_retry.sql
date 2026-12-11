begin;
create function public.create_training_diary_once(p_request_id uuid,p_team_id uuid,p_athlete_id uuid,p_log_date date,p_detail text,p_metrics jsonb default '{}'::jsonb)
returns uuid language plpgsql security invoker set search_path=''
as $$
declare existing uuid; m record;
begin
 if auth.uid() is null or p_request_id is null then raise exception 'Invalid request'; end if;
 if not public.is_team_member(p_team_id) or not (public.is_team_coach(p_team_id) or exists(select 1 from public.athletes a where a.team_id=p_team_id and a.id=p_athlete_id and a.user_id=auth.uid() and a.status='active')) then raise exception 'Not authorized'; end if;
 if p_log_date is null or p_detail is null or char_length(btrim(p_detail)) not between 1 and 20000 then raise exception 'Invalid diary'; end if;
 if p_metrics is null or jsonb_typeof(p_metrics)<>'object' then raise exception 'Invalid metrics'; end if;
 if (select count(*) from jsonb_each(p_metrics))>100 then raise exception 'Too many metrics'; end if;
 perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(p_request_id::text,0));
 select id into existing from public.training_logs where id=p_request_id and team_id=p_team_id and athlete_id=p_athlete_id;
 if existing is not null then
  if not exists(select 1 from public.training_logs where id=existing and log_date=p_log_date and detail=btrim(p_detail)) or
   (select coalesce(jsonb_object_agg(metric_id::text,value),'{}'::jsonb) from public.training_metric_values where team_id=p_team_id and athlete_id=p_athlete_id and log_id=existing)<>p_metrics then raise exception 'Request identity already used with different data'; end if;
  return existing;
 end if;
 insert into public.training_logs(id,team_id,athlete_id,log_date,detail) values(p_request_id,p_team_id,p_athlete_id,p_log_date,btrim(p_detail));
 for m in select key,value from jsonb_each(p_metrics) loop
  if jsonb_typeof(m.value)<>'number' or (m.value::text)::numeric<0 or (m.value::text)::numeric<>round((m.value::text)::numeric,3) then raise exception 'Invalid metric'; end if;
  insert into public.training_metric_values(team_id,athlete_id,log_id,metric_id,value) values(p_team_id,p_athlete_id,p_request_id,m.key::uuid,(m.value::text)::numeric);
 end loop;
 return p_request_id;
end;
$$;
revoke all on function public.create_training_diary_once(uuid,uuid,uuid,date,text,jsonb) from public,anon,authenticated;
grant execute on function public.create_training_diary_once(uuid,uuid,uuid,date,text,jsonb) to authenticated;
commit;
