-- Runs after diary_checks.sql on the disposable database.
set role authenticated;
select set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000001',false);
do $$
declare t uuid:='00000000-0000-0000-0000-000000000001'; a uuid:='20000000-0000-0000-0000-000000000001'; l uuid:='40000000-0000-0000-0000-000000000001'; old_values jsonb:='{"detail":"edited","times":null,"distance_km":null}'; new_values jsonb:='{"detail":"corrected","times":"3:20","distance_km":5}'; cid uuid;
begin
 begin
 update public.training_logs set detail='bypass' where id=l;
 raise exception 'direct coach edit succeeded' using errcode='XX000';
 exception when insufficient_privilege then null;
 end;
 begin
 update public.training_logs set log_date=log_date+1 where id=l;
 raise exception 'direct coach date edit succeeded' using errcode='XX000';
 exception when insufficient_privilege then null;
 end;
 begin
 perform public.edit_training_diary(t,a,l,'2026-12-12','edited','{}');
 raise exception 'legacy RPC allowed a coach to edit a diary' using errcode='XX000';
 exception when insufficient_privilege then null;
 end;
 cid:=public.correct_training_log(t,a,l,old_values,'corrected','3:20',5,null);
 if cid is null or not exists(select 1 from public.training_log_corrections c where c.id=cid and c.log_id=l and c.corrected_by=auth.uid() and c.before_values=old_values and c.after_values=new_values and c.reason is null) then raise exception 'audit missing'; end if;
 if public.correct_training_log(t,a,l,new_values,'corrected','3:20',5,null) is not null then raise exception 'noop created audit'; end if;
 begin
 perform public.correct_training_log(t,a,l,old_values,'stale',null,1,null);
 raise exception 'stale edit succeeded' using errcode='XX000';
 exception when raise_exception then null;
 end;
 if (select count(*) from public.training_log_corrections)<>1 then raise exception 'audit count'; end if;
 if not exists(select 1 from public.training_logs where id=l and detail='corrected' and times='3:20' and distance_km=5 and intensity=7 and condition=9) then raise exception 'objective update or score preservation failed'; end if;
end $$;
select set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000003',false);
do $$begin
 if exists(select 1 from public.training_log_corrections) then raise exception 'parent audit leak'; end if;
 begin
 perform public.correct_training_log('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','40000000-0000-0000-0000-000000000001','{}','denied',null,null,null);
 raise exception 'parent correction succeeded' using errcode='XX000';
 exception when insufficient_privilege then null;
 end;
end $$;
select set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000004',false);
do $$begin
 if exists(select 1 from public.training_log_corrections) then raise exception 'cross-team audit leak'; end if;
end $$;
reset role;
insert into public.team_members values ('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000002','athlete');
set role authenticated;
select set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000002',false);
do $$begin
 update public.training_logs set detail='self edit' where id='40000000-0000-0000-0000-000000000001';
 if not found then raise exception 'athlete self edit blocked'; end if;
 if exists(select 1 from public.training_log_corrections) then raise exception 'athlete audit leak'; end if;
end $$;
reset role;
set role anon;
do $$begin
 if has_function_privilege(current_user,'public.correct_training_log(uuid,uuid,uuid,jsonb,text,text,numeric,text)','execute') then raise exception 'anonymous correction grant'; end if;
end $$;
reset role;
