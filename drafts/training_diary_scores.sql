-- Draft for isolated staging; do not apply to production without approval.
-- Requires existing diary and metric migrations; preserves historical fatigue.
begin;
create function public.create_training_diary_once_with_scores(p_request_id uuid,p_team_id uuid,p_athlete_id uuid,p_log_date date,p_detail text,p_metrics jsonb,p_scores jsonb)
returns uuid language plpgsql security invoker set search_path=''
as $$
declare existing uuid; m record;
begin
 if auth.uid() is null or p_request_id is null then raise exception 'Invalid request'; end if;
 if not public.is_team_member(p_team_id) or not (public.is_team_coach(p_team_id) or exists(select 1 from public.athletes a where a.team_id=p_team_id and a.id=p_athlete_id and a.user_id=auth.uid() and a.status='active')) then raise exception 'Not authorized'; end if;
 if p_log_date is null or p_detail is null or char_length(btrim(p_detail)) not between 1 and 20000 then raise exception 'Invalid diary'; end if;
 if p_metrics is null or jsonb_typeof(p_metrics)<>'object' then raise exception 'Invalid metrics'; end if;
 if (select count(*) from jsonb_each(p_metrics))>100 then raise exception 'Too many metrics'; end if;
 if p_scores is null or jsonb_typeof(p_scores)<>'object' then raise exception 'Invalid scores'; end if;
 if exists(select 1 from jsonb_each(p_scores) s where case when s.key in ('intensity','condition') then case jsonb_typeof(s.value) when 'null' then false when 'number' then (s.value::text)::numeric not between 1 and 10 or (s.value::text)::numeric<>trunc((s.value::text)::numeric) else true end when s.key='distance_km' then case jsonb_typeof(s.value) when 'null' then false when 'number' then (s.value::text)::numeric not between 0 and 999999 or (s.value::text)::numeric<>round((s.value::text)::numeric,3) else true end else true end) then raise exception 'Invalid scores'; end if;
 perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(p_request_id::text,0));
 select id into existing from public.training_logs where id=p_request_id and team_id=p_team_id and athlete_id=p_athlete_id;
 if existing is not null then
  if not exists(select 1 from public.training_logs where id=existing and log_date=p_log_date and detail=btrim(p_detail) and intensity is not distinct from (p_scores->>'intensity')::integer and condition is not distinct from (p_scores->>'condition')::integer and distance_km is not distinct from (p_scores->>'distance_km')::numeric) or
   (select coalesce(jsonb_object_agg(metric_id::text,value),'{}'::jsonb) from public.training_metric_values where team_id=p_team_id and athlete_id=p_athlete_id and log_id=existing)<>p_metrics then raise exception 'Request identity already used with different data'; end if;
  return existing;
 end if;
 insert into public.training_logs(id,team_id,athlete_id,log_date,detail,intensity,condition,distance_km) values(p_request_id,p_team_id,p_athlete_id,p_log_date,btrim(p_detail),(p_scores->>'intensity')::integer,(p_scores->>'condition')::integer,(p_scores->>'distance_km')::numeric);
 for m in select key,value from jsonb_each(p_metrics) loop
  if jsonb_typeof(m.value)<>'number' or (m.value::text)::numeric<0 or (m.value::text)::numeric<>round((m.value::text)::numeric,3) then raise exception 'Invalid metric'; end if;
  insert into public.training_metric_values(team_id,athlete_id,log_id,metric_id,value) values(p_team_id,p_athlete_id,p_request_id,m.key::uuid,(m.value::text)::numeric);
 end loop;
 return p_request_id;
end;
$$;
revoke all on function public.create_training_diary_once_with_scores(uuid,uuid,uuid,date,text,jsonb,jsonb) from public,anon,authenticated;
grant execute on function public.create_training_diary_once_with_scores(uuid,uuid,uuid,date,text,jsonb,jsonb) to authenticated;
create function public.edit_training_diary_with_scores(p_team_id uuid,p_athlete_id uuid,p_log_id uuid,p_log_date date,p_detail text,p_metrics jsonb,p_scores jsonb)
returns uuid language plpgsql security invoker set search_path=''
as $$
declare m record; affected uuid;
begin
 if auth.uid() is null then raise exception 'Authentication required'; end if;
 if p_log_date is null or p_detail is null or char_length(btrim(p_detail)) not between 1 and 20000 then raise exception 'Invalid diary'; end if;
 if p_metrics is null or jsonb_typeof(p_metrics)<>'object' then raise exception 'Invalid metrics'; end if;
 if (select count(*) from jsonb_each(p_metrics))>100 then raise exception 'Too many metrics'; end if;
 if not public.is_team_member(p_team_id) or not exists(select 1 from public.athletes a where a.team_id=p_team_id and a.id=p_athlete_id and a.user_id=auth.uid() and a.status='active') then raise exception 'Not authorized'; end if;
 if p_scores is null or jsonb_typeof(p_scores)<>'object' then raise exception 'Invalid scores'; end if;
 if exists(select 1 from jsonb_each(p_scores) s where case when s.key in ('intensity','condition') then case jsonb_typeof(s.value) when 'null' then false when 'number' then (s.value::text)::numeric not between 1 and 10 or (s.value::text)::numeric<>trunc((s.value::text)::numeric) else true end when s.key='distance_km' then case jsonb_typeof(s.value) when 'null' then false when 'number' then (s.value::text)::numeric not between 0 and 999999 or (s.value::text)::numeric<>round((s.value::text)::numeric,3) else true end else true end) then raise exception 'Invalid scores'; end if;
 update public.training_logs set log_date=p_log_date,detail=btrim(p_detail),intensity=case when p_scores ? 'intensity' then (p_scores->>'intensity')::integer else intensity end,condition=case when p_scores ? 'condition' then (p_scores->>'condition')::integer else condition end,distance_km=case when p_scores ? 'distance_km' then (p_scores->>'distance_km')::numeric else distance_km end
 where team_id=p_team_id and athlete_id=p_athlete_id and id=p_log_id returning id into affected;
 if affected is null then raise exception 'Diary not editable'; end if;
 for m in select key,value from jsonb_each(p_metrics) loop
  if jsonb_typeof(m.value)='null' then
   delete from public.training_metric_values where team_id=p_team_id and athlete_id=p_athlete_id and log_id=p_log_id and metric_id=m.key::uuid;
  elsif jsonb_typeof(m.value)='number' then
   if (m.value::text)::numeric<0 then raise exception 'Negative metric'; end if;
   update public.training_metric_values set value=(m.value::text)::numeric
   where team_id=p_team_id and athlete_id=p_athlete_id and log_id=p_log_id and metric_id=m.key::uuid;
   if not found then
    insert into public.training_metric_values(team_id,athlete_id,log_id,metric_id,value)
    values(p_team_id,p_athlete_id,p_log_id,m.key::uuid,(m.value::text)::numeric);
   end if;
  else raise exception 'Invalid metric value';
  end if;
 end loop;
 return affected;
end;
$$;
revoke all on function public.edit_training_diary_with_scores(uuid,uuid,uuid,date,text,jsonb,jsonb) from public,anon,authenticated;
grant execute on function public.edit_training_diary_with_scores(uuid,uuid,uuid,date,text,jsonb,jsonb) to authenticated;
commit;
