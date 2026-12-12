begin;
insert into public.team_events(team_id,title,event_type,event_date,end_date,cancelled)
values
 ('00000000-0000-0000-0000-000000000001','Fixture multi-day','camp','2075-04-01','2075-04-03',false),
 ('00000000-0000-0000-0000-000000000001','Fixture cancelled','practice','2075-04-02',null,true),
 ('00000000-0000-0000-0000-000000000001','Fixture previous year','practice','2075-03-31',null,false),
 ('00000000-0000-0000-0000-000000000002','Fixture other team','practice','2075-04-01',null,false);
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
do $$
declare r jsonb;
begin
 r:=public.team_annual_report_046('00000000-0000-0000-0000-000000000001',2075);
 if r->'activity' is distinct from '[{"month":"2075-04-01","kind":"camp","total":1}]'::jsonb
  then raise exception 'Unexpected annual activity report: %',r; end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$ begin
 perform public.team_annual_report_046('00000000-0000-0000-0000-000000000001',2075);
 raise exception 'Guardian accessed report';
exception when insufficient_privilege then null;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000005';
do $$ begin
 perform public.team_annual_report_046('00000000-0000-0000-0000-000000000001',2075);
 raise exception 'Other team accessed report';
exception when insufficient_privilege then null;
end $$;
rollback;
