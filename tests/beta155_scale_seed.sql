-- Synthetic data only. This file must only be run in the locally provisioned fixture.
-- 6 teams, each 1003 athletes, independent coach, parent and athlete identities.
insert into auth.users(id)
select md5('scale-coach-'||t)::uuid from generate_series(1,6)t
union all select md5('scale-athlete-'||t||'-'||i)::uuid from generate_series(1,6)t cross join generate_series(1,1003)i
union all select md5('scale-parent-'||t||'-'||i)::uuid from generate_series(1,6)t cross join generate_series(1,1003)i
union all select md5('scale-outsider')::uuid;
insert into public.teams(id,name)
select md5('scale-team-'||t)::uuid, 'Synthetic scale team '||t from generate_series(1,6)t;
insert into public.team_members(team_id,user_id,role)
select md5('scale-team-'||t)::uuid,md5('scale-coach-'||t)::uuid,'coach' from generate_series(1,6)t
union all select md5('scale-team-'||t)::uuid,md5('scale-athlete-'||t||'-'||i)::uuid,'athlete' from generate_series(1,6)t cross join generate_series(1,1003)i
union all select md5('scale-team-'||t)::uuid,md5('scale-parent-'||t||'-'||i)::uuid,'parent' from generate_series(1,6)t cross join generate_series(1,1003)i;
insert into public.athletes(id,team_id,user_id,status,name,event,grade,competition_category)
select md5('scale-roster-'||t||'-'||i)::uuid,md5('scale-team-'||t)::uuid,md5('scale-athlete-'||t||'-'||i)::uuid,
 'active','Synthetic '||lpad(((i*37)%1009)::text,4,'0'),'1500m','中1','male'
from generate_series(1,6)t cross join generate_series(1,1003)i;
insert into public.parent_links(team_id,athlete_id,parent_user_id)
select md5('scale-team-'||t)::uuid,md5('scale-roster-'||t||'-'||i)::uuid,md5('scale-parent-'||t||'-'||i)::uuid
from generate_series(1,6)t cross join generate_series(1,1003)i;
-- Share only the first diary in each team; second parent's diary remains private.
insert into public.diary_parent_grants(team_id,athlete_id,owner_id)
select md5('scale-team-'||t)::uuid,md5('scale-roster-'||t||'-1')::uuid,md5('scale-athlete-'||t||'-1')::uuid
from generate_series(1,6)t;
insert into public.training_logs(id,team_id,athlete_id,log_date,detail,times,distance_km,duration_minutes)
select md5('scale-log-'||t||'-'||i||'-'||d)::uuid,md5('scale-team-'||t)::uuid,md5('scale-roster-'||t||'-'||i)::uuid,
 date '2026-12-24'-d,'Synthetic workout','4:20',5,30
from generate_series(1,3)t cross join generate_series(1,1003)i cross join generate_series(0,119)d;
-- 360 diary days and an additional same-day workout for selected athletes.
insert into public.training_logs(id,team_id,athlete_id,log_date,detail,times,distance_km,duration_minutes)
select md5('scale-log-'||t||'-1-'||d)::uuid,md5('scale-team-'||t)::uuid,md5('scale-roster-'||t||'-1')::uuid,
 date '2026-12-24'-d,'Synthetic workout','4:20',5,30
from generate_series(1,3)t cross join generate_series(120,359)d;
insert into public.training_logs(id,team_id,athlete_id,log_date,detail,times,distance_km,duration_minutes)
select md5('scale-extra-'||t||'-1-'||d)::uuid,md5('scale-team-'||t)::uuid,md5('scale-roster-'||t||'-1')::uuid,
 date '2026-12-24'-d,'Synthetic second workout','4:20',3,18
from generate_series(1,3)t cross join generate_series(0,119)d;
