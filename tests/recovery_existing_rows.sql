insert into public.teams(id,name) values
 ('00000000-0000-0000-0000-000000000001','Fixture A team'),
 ('00000000-0000-0000-0000-000000000002','Fixture B team');
insert into public.team_members(team_id,user_id,role) values
 ('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000001','coach'),
 ('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000002','athlete'),
 ('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000003','parent'),
 ('00000000-0000-0000-0000-000000000002','10000000-0000-0000-0000-000000000005','coach');
insert into public.athletes(id,team_id,user_id,status,name,event,grade) values
 ('20000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000002','active','Synthetic A','100m','中1');
insert into public.parent_links values
 ('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000003');
insert into public.training_logs(id,team_id,athlete_id,log_date,detail,times,distance_km,condition,fatigue,sleep_hours,weight_kg,duration_minutes) values
 ('70000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','2026-12-08','架空の日誌','3:40',4.25,8,6,7.5,42,30);
insert into public.team_events(team_id,id,event_type,cancelled,attendance_required,event_date,title) values
 ('00000000-0000-0000-0000-000000000001','70000000-0000-0000-0000-000000000002','practice',false,true,'2026-12-08','Fixture practice');
insert into public.event_attendance(team_id,event_id,athlete_id,status) values
 ('00000000-0000-0000-0000-000000000001','70000000-0000-0000-0000-000000000002','20000000-0000-0000-0000-000000000001','attending');
insert into public.competition_records(team_id,athlete_id,event,result_value,result_unit,competition_date,approval_status,official,competition_name,created_by)
values('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','100m',14,'seconds','2026-12-08','approved',true,'Fixture meet','10000000-0000-0000-0000-000000000002');
