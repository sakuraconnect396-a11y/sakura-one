begin;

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
grant select(environment),update(environment) on public.training_logs to authenticated;

-- Existing coach corrections remain separate and audited.
create function public.guard_training_diary_environment()
returns trigger language plpgsql security invoker set search_path='' as $$
begin
 if new.environment is distinct from old.environment and current_user in ('authenticated','anon')
 and not exists (
  select 1 from public.athletes a where a.team_id=old.team_id and a.id=old.athlete_id
   and a.user_id=auth.uid() and a.status='active'
 ) then raise exception 'Only the active athlete can edit the environment' using errcode='42501'; end if;
 return new;
end $$;
revoke all on function public.guard_training_diary_environment() from public,anon,authenticated;
create trigger guard_training_diary_environment before update of environment on public.training_logs
for each row execute function public.guard_training_diary_environment();

create function public.create_training_diary_with_environment(
 p_request_id uuid,p_team_id uuid,p_athlete_id uuid,p_log_date date,p_detail text,
 p_metrics jsonb,p_scores jsonb,p_location_id uuid,p_environment jsonb
) returns uuid language plpgsql security invoker set search_path='' as $$
declare previous jsonb; had_row boolean; saved uuid;
begin
 perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(p_request_id::text,0));
 select environment into previous from public.training_logs
 where id=p_request_id and team_id=p_team_id and athlete_id=p_athlete_id;
 had_row:=found;
 saved:=public.create_training_diary_with_venue(p_request_id,p_team_id,p_athlete_id,p_log_date,p_detail,p_metrics,p_scores,p_location_id);
 if had_row then
  if previous is distinct from p_environment then raise exception 'Request identity already used with different environment'; end if;
 else
  update public.training_logs set environment=p_environment where id=saved and team_id=p_team_id and athlete_id=p_athlete_id;
  if not found then raise exception 'Environment save failed'; end if;
 end if;
 return saved;
end $$;

create function public.edit_training_diary_with_environment(
 p_team_id uuid,p_athlete_id uuid,p_log_id uuid,p_log_date date,p_detail text,
 p_metrics jsonb,p_scores jsonb,p_location_id uuid,p_environment jsonb
) returns uuid language plpgsql security invoker set search_path='' as $$
declare saved uuid;
begin
 saved:=public.edit_training_diary_with_venue(p_team_id,p_athlete_id,p_log_id,p_log_date,p_detail,p_metrics,p_scores,p_location_id);
 update public.training_logs set environment=p_environment where id=saved and team_id=p_team_id and athlete_id=p_athlete_id;
 if not found then raise exception 'Environment save failed'; end if;
 return saved;
end $$;

revoke all on function public.create_training_diary_with_environment(uuid,uuid,uuid,date,text,jsonb,jsonb,uuid,jsonb),public.edit_training_diary_with_environment(uuid,uuid,uuid,date,text,jsonb,jsonb,uuid,jsonb) from public,anon,authenticated;
grant execute on function public.create_training_diary_with_environment(uuid,uuid,uuid,date,text,jsonb,jsonb,uuid,jsonb),public.edit_training_diary_with_environment(uuid,uuid,uuid,date,text,jsonb,jsonb,uuid,jsonb) to authenticated;
commit;
