begin;
create function pg_temp.recovery_read() returns jsonb language sql as $$
 select public.read_health_040('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001',
  '2026-12-08','2026-12-08',array['condition','sleep_hours','diary_condition','diary_fatigue','diary_sleep','injury','legacy_weight'])
$$;
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000002';
do $$ begin
 if jsonb_array_length(pg_temp.recovery_read())<>7 then raise exception 'Owner lost restored health rows';end if;
 if not exists(select 1 from public.health_access_history_040 where fields=array['condition'])
 then raise exception 'Pre-backup audit row missing after restore'; end if;
 if has_column_privilege(current_user,'public.training_logs','condition','SELECT')
   or has_table_privilege(current_user,'public.wellness_entries','SELECT')
   or has_table_privilege(current_user,'public.injury_entries','SELECT')
 then raise exception 'Raw health grants changed on restore'; end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$ begin
 if (select array_agg(v->>'field') from jsonb_array_elements(pg_temp.recovery_read()) v) is distinct from array['condition']
 then raise exception 'Linked guardian scope changed on restore'; end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000006';
do $$ begin
 if (select array_agg(v->>'field') from jsonb_array_elements(pg_temp.recovery_read()) v) is distinct from array['diary_fatigue']
 then raise exception 'Assigned staff scope changed on restore'; end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000005';
do $$ begin
 if jsonb_array_length(pg_temp.recovery_read())<>0 then raise exception 'Other team saw restored health data';end if;
 begin
  perform public.staff_dashboard_040('00000000-0000-0000-0000-000000000001','2026-12-08');
  raise exception 'Other team reached restored dashboard';
 exception when insufficient_privilege then null;
 end;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000002';
update public.wellness_preferences set scope='private' where field='diary_fatigue';
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000006';
do $$ begin
 if jsonb_array_length(pg_temp.recovery_read())<>0 then raise exception 'Consent withdrawal failed after restore';end if;
end $$;
reset role;
set local role anon;
do $$ begin
 if has_function_privilege(current_user,'public.read_health_040(uuid,uuid,date,date,text[])','EXECUTE')
 then raise exception 'Anonymous health function privilege restored';end if;
end $$;
rollback;
