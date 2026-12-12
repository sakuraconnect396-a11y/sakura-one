-- Synthetic baseline, before any 0.35–0.40 migration.
alter table public.teams add column name text not null default 'Fixture team';
alter table public.parent_links add primary key(team_id,athlete_id,parent_user_id);
alter table public.training_logs add column weather text, add column fatigue integer,
 add column duration_minutes integer, add column sleep_hours numeric, add column weight_kg numeric;
grant select(weather,fatigue,duration_minutes,sleep_hours,weight_kg),update(duration_minutes) on public.training_logs to authenticated;
alter table public.team_events
 add column title text not null default 'Fixture event',add column location text,add column notes text,
 add column start_time time,add column end_time time,add column end_date date;
alter table public.event_attendance add column reason text;
alter table public.competition_records add column wind numeric,add column competition_name text not null default 'Fixture meet';
alter table public.notifications enable row level security;
grant select on public.notifications to authenticated;
create policy recovery_notification_owner on public.notifications for select to authenticated
 using(user_id=auth.uid() and public.is_team_member(team_id));
insert into auth.users(id) values ('10000000-0000-0000-0000-000000000006');
insert into public.teams(id,name) values
 ('00000000-0000-0000-0000-000000000001','Fixture A team'),
 ('00000000-0000-0000-0000-000000000002','Fixture B team');
insert into public.team_members values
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
insert into public.team_events(team_id,id,event_type,cancelled,attendance_required,event_date) values
 ('00000000-0000-0000-0000-000000000001','70000000-0000-0000-0000-000000000002','practice',false,true,'2026-12-08');
insert into public.event_attendance(team_id,event_id,athlete_id,status) values
 ('00000000-0000-0000-0000-000000000001','70000000-0000-0000-0000-000000000002','20000000-0000-0000-0000-000000000001','attending');
insert into public.competition_records(team_id,athlete_id,event,result_value,result_unit,competition_date,approval_status,official)
values('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','100m',14,'seconds','2026-12-08','approved',true);
