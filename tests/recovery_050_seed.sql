insert into public.team_events(id,team_id,title,event_type,event_date)
values('50000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000001','Synthetic recovery camp','camp','2026-12-21');
insert into public.event_attendance(team_id,event_id,athlete_id)
values('00000000-0000-0000-0000-000000000001','50000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001');
begin;
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
insert into public.organization_modules_041(team_id,club_finance)
values('00000000-0000-0000-0000-000000000001',true);
insert into public.club_cash_entries_041(team_id,kind,title,amount,occurred_on)
values('00000000-0000-0000-0000-000000000001','income','Synthetic recovery payment',3000,'2026-12-20');
select set_config('test.recovery_trial',public.set_club_trial_link_042('00000000-0000-0000-0000-000000000001',true)::text,true);
insert into public.club_inventory_044(team_id,kind,name) values
 ('00000000-0000-0000-0000-000000000001','equipment','Synthetic recovery cone');
select public.record_club_inventory_044('00000000-0000-0000-0000-000000000001',(select id from public.club_inventory_044 where name='Synthetic recovery cone'),
  '50000000-0000-0000-0000-000000000003',4,'receipt');
insert into public.staff_operations_045(team_id,kind,happened_on,subject,minutes,compensation_yen)
values('00000000-0000-0000-0000-000000000001','shift','2026-12-20','Synthetic recovery staff',60,2000);
insert into public.trip_plans_049(team_id,event_id,meeting_place,published)
values('00000000-0000-0000-0000-000000000001','50000000-0000-0000-0000-000000000001','Synthetic meeting place',true);
set local role anon;
select public.submit_club_trial_042(current_setting('test.recovery_trial')::uuid,'Synthetic recovery contact','recovery@example.invalid','search');
commit;
