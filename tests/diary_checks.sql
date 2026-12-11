-- Synthetic role and diary integration checks.
insert into teams values ('00000000-0000-0000-0000-000000000001'),('00000000-0000-0000-0000-000000000002');
insert into team_members values
('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000001','coach'),
('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000002','athlete'),
('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000003','parent'),
('00000000-0000-0000-0000-000000000002','10000000-0000-0000-0000-000000000004','coach'),
('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000005','parent');
insert into athletes values ('20000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000002','active','Synthetic A','distance');
insert into parent_links values ('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000003');
insert into training_metric_definitions(id,team_id,label,unit,event_scope) values ('30000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000001','Distance','km',array['distance']);
set role authenticated;
select set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000002',false);
do $$
declare t uuid:='00000000-0000-0000-0000-000000000001'; a uuid:='20000000-0000-0000-0000-000000000001'; l uuid:='40000000-0000-0000-0000-000000000001'; m jsonb:='{"30000000-0000-0000-0000-000000000001":5}'; s jsonb:='{"intensity":7,"condition":8}';
begin
 if create_training_diary_once_with_scores(l,t,a,'2026-12-11','test',m,s)<>l then raise exception 'create failed'; end if;
 if create_training_diary_once_with_scores(l,t,a,'2026-12-11','test',m,s)<>l then raise exception 'retry failed'; end if;
 if (select count(*) from training_logs)<>1 then raise exception 'duplicate'; end if;
 if edit_training_diary_with_scores(t,a,l,'2026-12-11','edited',m,'{"condition":9}')<>l then raise exception 'edit failed'; end if;
 if not exists(select 1 from training_logs where id=l and condition=9 and intensity=7 and detail='edited') then raise exception 'edit mismatch'; end if;
 if (select total from get_training_metric_totals(t,a,'2026-12-01','2027-01-01')) is distinct from 5::numeric then raise exception 'total mismatch'; end if;
 begin
 perform create_training_diary_once_with_scores(gen_random_uuid(),t,a,'2026-12-11','invalid','{"30000000-0000-0000-0000-000000000001":-1}',s);
 raise exception 'unexpected success' using errcode='XX000';
 exception when raise_exception then null;
 end;
 if (select count(*) from training_logs)<>1 then raise exception 'rollback failed'; end if;
end $$;
select set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000003',false);
do $$begin
 if (select count(*) from training_logs)<>1 then raise exception 'parent read failed'; end if;
 begin
 perform edit_training_diary_with_scores('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','40000000-0000-0000-0000-000000000001','2026-12-11','forbidden','{}','{}');
 raise exception 'parent write succeeded' using errcode='XX000';
 exception when raise_exception or insufficient_privilege then null;
 end;
end $$;
select set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000005',false);
do $$begin if exists(select 1 from training_logs) or exists(select 1 from training_metric_values) then raise exception 'unlinked parent leak'; end if;end $$;
select set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000004',false);
do $$begin if exists(select 1 from training_logs) or exists(select 1 from training_metric_values) then raise exception 'cross-team leak'; end if;end $$;
select set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000001',false);
do $$begin if (select count(*) from training_logs)<>1 then raise exception 'coach read failed'; end if;end $$;
reset role;
delete from team_members where user_id='10000000-0000-0000-0000-000000000002';
set role authenticated;
select set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000002',false);
do $$begin if exists(select 1 from training_logs) then raise exception 'revoked access leak'; end if;end $$;
reset role;
set role anon;
do $$begin
 if has_function_privilege(current_user,'public.create_training_diary_once_with_scores(uuid,uuid,uuid,date,text,jsonb,jsonb)','execute') then raise exception 'anonymous RPC grant'; end if;
end $$;
reset role;
