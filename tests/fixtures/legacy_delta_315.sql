-- Disposable legacy fixture only. Apply inside a single transaction.
do $$begin
 if current_setting('sakura.legacy_delta_fixture',true) is distinct from 'yes'
   or to_regclass('auth.identities') is not null or to_regclass('storage.objects') is not null
 then raise exception 'fixture required'; end if;
end$$;
lock table athletes, monthly_fees, team_events, training_logs in access exclusive mode;
revoke select on public.athletes from authenticated;
grant select(created_at,event,grade,id,name,status,team_id,user_id) on public.athletes to authenticated;
revoke insert on public.athletes from authenticated;
grant insert(created_at,event,grade,id,name,status,team_id,user_id) on public.athletes to authenticated;
revoke select on public.monthly_fees from authenticated;
grant select(amount,athlete_id,base_amount,billing_month,confirmed_by,course_name,created_at,discount_amount,due_date,id,notes,paid_at,payment_method,payment_status,team_id) on public.monthly_fees to authenticated;
revoke select on public.team_events from authenticated;
grant select(attendance_required,cancelled,created_at,end_date,end_time,event_date,event_type,id,location,notes,start_time,team_id,title) on public.team_events to authenticated;
revoke insert on public.team_events from authenticated;
grant insert(attendance_required,cancelled,created_at,end_date,end_time,event_date,event_type,id,location,notes,start_time,team_id,title) on public.team_events to authenticated;
revoke select on public.training_logs from authenticated;
grant select(athlete_id,comment,created_at,custom_fields,detail,distance_km,duration_minutes,id,intensity,log_date,team_id,times,weather) on public.training_logs to authenticated;
revoke insert on public.training_logs from authenticated;
grant insert(athlete_id,comment,condition,created_at,custom_fields,detail,distance_km,duration_minutes,fatigue,id,intensity,log_date,sleep_hours,team_id,times,weather,weight_kg) on public.training_logs to authenticated;
create table public.team_locations(id uuid primary key default gen_random_uuid(),team_id uuid not null references public.teams(id) on delete cascade,name text not null check(length(btrim(name)) between 1 and 80),is_active boolean not null default true,created_at timestamptz not null default now(),unique(team_id,name),unique(team_id,id));
alter table public.team_locations enable row level security;
revoke all on public.team_locations from public,anon,authenticated;
alter table public.team_locations add column practice_days smallint check(practice_days between 1 and 127);
alter table public.athletes add column competition_category text check(competition_category in ('male','female'));
alter table public.monthly_fees add column sibling_discount_amount integer default 0 not null
 check(sibling_discount_amount between 0 and discount_amount);
alter table public.team_events
 add column calendar_closure boolean default false not null check(not calendar_closure or (event_type='other' and not attendance_required)),
 add column calendar_discipline text check(length(calendar_discipline)<=120),
 add column calendar_goal text check(length(calendar_goal)<=120),
 add column calendar_location_id uuid, add column series_120 uuid,
 add foreign key(team_id,calendar_location_id) references public.team_locations(team_id,id);
alter table public.training_logs add column location_id uuid,
 add foreign key(team_id,location_id) references public.team_locations(team_id,id),
 add column session_kind text check(session_kind in ('early','morning','afternoon','evening','other','rest'));


alter table public.training_logs add column environment jsonb;
alter table public.training_logs add constraint training_logs_environment_check check (
 environment is null or (
  jsonb_typeof(environment)='object'
  and environment - array['weather','surface','temperature','humidity','wind_speed','wind_direction'] = '{}'::jsonb
  and (not environment ? 'weather' or environment->>'weather' in ('sunny','cloudy','rain','snow','other'))
  and (not environment ? 'surface' or environment->>'surface' in ('track','road','grass','dirt','other'))
  and (not environment ? 'wind_direction' or environment->>'wind_direction' in ('N','NE','E','SE','S','SW','W','NW','calm'))
  and (not environment ? 'temperature' or case when jsonb_typeof(environment->'temperature')='number' then (environment->>'temperature')::numeric between -100 and 100 else false end)
  and (not environment ? 'humidity' or case when jsonb_typeof(environment->'humidity')='number' then (environment->>'humidity')::numeric between 0 and 100 else false end)
  and (not environment ? 'wind_speed' or case when jsonb_typeof(environment->'wind_speed')='number' then (environment->>'wind_speed')::numeric between 0 and 150 else false end)
 ) is true
);
