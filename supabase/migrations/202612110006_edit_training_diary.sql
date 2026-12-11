begin;
create function public.edit_training_diary(p_team_id uuid,p_athlete_id uuid,p_log_id uuid,p_log_date date,p_detail text,p_metrics jsonb default '{}'::jsonb)
returns uuid language plpgsql security invoker set search_path=''
as $$
declare m record; affected uuid;
begin
 if auth.uid() is null then raise exception 'Authentication required'; end if;
 if not public.is_team_member(p_team_id) or not exists(
  select 1 from public.athletes a
  where a.team_id=p_team_id and a.id=p_athlete_id and a.user_id=auth.uid() and a.status='active'
 ) then raise exception 'Not authorized' using errcode='42501'; end if;
 if p_log_date is null or p_detail is null or char_length(btrim(p_detail)) not between 1 and 20000 then raise exception 'Invalid diary'; end if;
 if p_metrics is null or jsonb_typeof(p_metrics)<>'object' then raise exception 'Invalid metrics'; end if;
 if (select count(*) from jsonb_each(p_metrics))>100 then raise exception 'Too many metrics'; end if;
 update public.training_logs set log_date=p_log_date,detail=btrim(p_detail)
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
revoke all on function public.edit_training_diary(uuid,uuid,uuid,date,text,jsonb) from public,anon,authenticated;
grant execute on function public.edit_training_diary(uuid,uuid,uuid,date,text,jsonb) to authenticated;
commit;
