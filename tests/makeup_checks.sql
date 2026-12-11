\set ON_ERROR_STOP on
insert into auth.users select ('00000000-0000-0000-0000-'||lpad(i::text,12,'0'))::uuid from generate_series(1,5) i;
insert into team_members values ('10000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000001','coach'),('10000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000002','athlete'),('10000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000003','parent'),('10000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000004','athlete');
insert into athletes values ('10000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000002','active');
insert into parent_links values ('10000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000003');
insert into team_events select '10000000-0000-0000-0000-000000000001',('30000000-0000-0000-0000-'||lpad(i::text,12,'0'))::uuid,'practice',false,true,current_date+7 from generate_series(1,3) i;
insert into event_attendance values ('10000000-0000-0000-0000-000000000001','30000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','absent',null);
set role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000003',false);
select public.submit_makeup_request('10000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','30000000-0000-0000-0000-000000000001','30000000-0000-0000-0000-000000000002') as rid \gset
do $$begin if (select count(*) from makeup_requests)<>1 then raise exception 'parent read failed'; end if; end$$;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000002',false);
do $$begin if (select count(*) from makeup_requests)<>1 then raise exception 'athlete read failed'; end if; begin perform public.decide_makeup_request('10000000-0000-0000-0000-000000000001',(select id from makeup_requests),true); raise exception 'unexpected approval'; exception when others then if sqlerrm<>'Access denied' then raise; end if; end; end$$;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000004',false);
do $$begin if (select count(*) from makeup_requests)<>0 then raise exception 'unrelated read leaked'; end if; end$$;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',false);
select public.decide_makeup_request('10000000-0000-0000-0000-000000000001',:'rid',true);
reset role;
do $$begin if (select count(*) from event_attendance where status='attending')<>1 or (select count(*) from event_attendance where status='absent')<>1 or (select count(*) from notifications)<>3 or (select count(*) from makeup_requests where status='approved')<>1 then raise exception 'approval invariant failed'; end if; end$$;
