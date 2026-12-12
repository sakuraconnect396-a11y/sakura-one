begin;
insert into public.training_team_settings(team_id,team_kind)
values('00000000-0000-0000-0000-000000000001','university')
on conflict(team_id) do update set team_kind=excluded.team_kind;
update public.athletes set competition_category='male'
 where id='20000000-0000-0000-0000-000000000001';
insert into public.athletes(id,team_id,name,status,competition_category)
values('20000000-0000-0000-0000-000000000048','00000000-0000-0000-0000-000000000001','Fixture former athlete','withdrawn','male');
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
insert into public.competition_records(team_id,athlete_id,competition_name,competition_date,event,result_value,result_unit,approval_status,official)
values
 ('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','Fixture meet','2075-04-01','Fixture time',13,'seconds','approved',true),
 ('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','Fixture meet','2075-04-01','Fixture distance',15,'meters','approved',true),
 ('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','Fixture previous','2075-03-31','Fixture time',12,'seconds','approved',true),
 ('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','Fixture previous','2075-03-31','Fixture distance',14,'meters','approved',true),
 ('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000048','Fixture former','2075-04-02','Fixture time',10,'seconds','approved',true),
 ('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','Fixture unofficial','2075-04-03','Fixture distance',25,'meters','approved',false);
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
do $$ declare r jsonb; begin
 r:=public.competitive_team_report_048('00000000-0000-0000-0000-000000000001',2075);
 if r->'annual' is distinct from '{"results":2,"athletes":1,"meet_days":1}'::jsonb
 or not (r->'best' @> '[{"event":"Fixture time","result":12},{"event":"Fixture distance","result":15}]'::jsonb)
 or r::text like '%20000000%' then raise exception 'Invalid competitive report: %',r;end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000005';
do $$ begin
 perform public.competitive_team_report_048('00000000-0000-0000-0000-000000000001',2075);
 raise exception 'Other team accessed report';
exception when insufficient_privilege then null;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$ begin
 perform public.competitive_team_report_048('00000000-0000-0000-0000-000000000001',2075);
 raise exception 'Guardian accessed report';
exception when insufficient_privilege then null;
end $$;
rollback;
