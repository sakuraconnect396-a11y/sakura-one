insert into public.wellness_age_settings values
 ('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','minor');
insert into public.wellness_staff values
 ('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000006');
insert into public.staff_permissions_040(team_id,user_id,role,dashboard_read) values
 ('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000006','trainer',true);
insert into public.injury_entries(team_id,athlete_id,kind,occurred_on,area,status) values
 ('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','athlete','2026-12-08','Synthetic area','rehab');
begin;
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000002';
select public.save_morning_check_039('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001',
 '2026-12-08','{"condition":4,"sleep_hours":7.5}','{"condition":"guardian","sleep_hours":"private","diary_fatigue":"staff","injury":"private"}');
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$ begin
 perform public.read_health_040('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001',
 '2026-12-08','2026-12-08',array['condition','sleep_hours','diary_fatigue','injury']);
end $$;
commit;
