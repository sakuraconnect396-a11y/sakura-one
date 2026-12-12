begin;
insert into public.training_team_settings(team_id,team_kind)
values('00000000-0000-0000-0000-000000000001','middle_school')
on conflict(team_id) do update set team_kind=excluded.team_kind;
insert into public.team_events(team_id,title,event_type,event_date,end_date,start_time,end_time,calendar_closure,attendance_required,cancelled)
values
 ('00000000-0000-0000-0000-000000000001','Camp across FY','camp','2075-03-31','2075-04-01','09:00','11:00',false,true,false),
 ('00000000-0000-0000-0000-000000000001','Overlapping practice','practice','2075-04-01',null,'10:00','12:00',false,true,false),
 ('00000000-0000-0000-0000-000000000001','Conflicting rest','other','2075-04-01',null,null,null,true,false,false),
 ('00000000-0000-0000-0000-000000000001','Rest day','other','2075-04-02',null,null,null,true,false,false),
 ('00000000-0000-0000-0000-000000000001','Time unconfirmed','practice','2075-04-03',null,null,null,false,true,false),
 ('00000000-0000-0000-0000-000000000001','Cancelled','practice','2075-04-04',null,'09:00','11:00',false,true,true);
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
do $$ declare r jsonb; begin
 r:=public.school_activity_report_047('00000000-0000-0000-0000-000000000001',2075);
 if r is distinct from '[{"month":"2075-04-01","activity_days":2,"rest_days":1,"conflicts":1,"unspecified_entries":1,"planned_minutes":180}]'::jsonb
 then raise exception 'Unexpected school activity: %',r;end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$ begin
 perform public.school_activity_report_047('00000000-0000-0000-0000-000000000001',2075);
 raise exception 'Parent accessed school report';
exception when insufficient_privilege then null;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000005';
do $$ begin
 perform public.school_activity_report_047('00000000-0000-0000-0000-000000000001',2075);
 raise exception 'Other team accessed school report';
exception when insufficient_privilege then null;
end $$;
rollback;
