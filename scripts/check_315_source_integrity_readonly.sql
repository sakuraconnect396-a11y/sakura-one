-- Run separately on the two sources while read-only. No row contents leave the DB.
with checks as (
 select 'membership_auth' as check_name, count(*) as failures from public.team_members m
 where not exists (select from auth.users u where u.id=m.user_id)
 union all select 'membership_team', count(*) from public.team_members m
 where not exists (select from public.teams t where t.id=m.team_id)
 union all select 'athlete_auth', count(*) from public.athletes a
 where a.user_id is not null and not exists (select from auth.users u where u.id=a.user_id)
 union all select 'athlete_team', count(*) from public.athletes a
 where not exists(select from public.teams t where t.id=a.team_id)
 union all select 'guardian_auth',count(*) from public.parent_links p
 where not exists(select from auth.users u where u.id=p.parent_user_id)
 union all select 'guardian_athlete', count(*) from public.parent_links p
 where not exists(select from public.athletes a where (a.team_id,a.id)=(p.team_id,p.athlete_id))
 union all select 'duplicate_billing_month',count(*) from
 (select 1 from public.monthly_fees group by team_id,athlete_id,billing_month having count(*)>1) d
 union all select 'attendance_event',count(*) from public.event_attendance x
 where not exists(select from public.team_events e where (e.team_id,e.id)=(x.team_id,x.event_id))
 union all select 'monthly_fees_athlete',count(*) from public.monthly_fees x
 where not exists(select from public.athletes a where (a.team_id,a.id)=(x.team_id,x.athlete_id))
 union all select 'training_logs_athlete',count(*) from public.training_logs x
 where not exists(select from public.athletes a where (a.team_id,a.id)=(x.team_id,x.athlete_id))
 union all select 'competition_records_athlete',count(*) from public.competition_records x
 where not exists(select from public.athletes a where (a.team_id,a.id)=(x.team_id,x.athlete_id))
 union all select 'event_attendance_athlete',count(*) from public.event_attendance x
 where not exists(select from public.athletes a where (a.team_id,a.id)=(x.team_id,x.athlete_id))
)
select count(*) as checks_run,count(*) filter(where failures>0) as failed_checks,
 coalesce(string_agg(check_name,',' order by check_name) filter(where failures>0),'') as needs_review
from checks;
