-- TEST ONLY. Restore the independently reviewed platform/permission delta to
-- the repository reference. Never execute on the live beta or production DB.
-- Platform roles have no login here. No real accounts or storage copied.
create role service_role nologin bypassrls;
create role supabase_auth_admin nologin;
create role dashboard_user nologin;
-- Supabase Auth uid resolves old and current JWT claim patterns.
-- Preserve the reviewed provider definition byte-for-byte (including its
-- trailing blank) without invisible whitespace in this fixture.
do $auth_fixture$
begin
 execute replace($auth_definition$create or replace function auth.uid() returns uuid language sql stable as $function$
  select@space@
  coalesce(
    nullif(current_setting('request.jwt.claim.sub', true), ''),
    (nullif(current_setting('request.jwt.claims', true), '')::jsonb ->> 'sub')
  )::uuid
$function$;$auth_definition$,'@space@',chr(32));
end $auth_fixture$;
alter function auth.uid() owner to supabase_auth_admin;
grant execute on function auth.uid() to dashboard_user;
-- Server service-role grants do not widen browser access. Other functions
-- retain repo definitions: these were verified identical by definition hash.
grant execute on function public.can_manage_attendance(uuid,uuid),public.check_record_approval(),public.guard_training_diary_environment(),public.is_team_coach(uuid),public.is_team_member(uuid),public.notify_athlete_update(),public.preview_training_metric_ranking(uuid,uuid,uuid[],date,date),public.preview_training_venue_ranking_052(uuid,uuid,uuid[],date,date,uuid),public.shared_distance_ranking(uuid,date,date,text,text,uuid),public.validate_training_log_location(),public.validate_training_metric_event_scope() to service_role;
-- Convert broad table grants to explicit columns, retaining the repository
-- effective rights except the two reviewed diary INSERT exclusions.
do $fixture$
declare tbl text; perm text; cols text;
begin
 foreach tbl in array array['athletes','competition_records','parent_links','team_members','teams','training_logs'] loop
  foreach perm in array array['select','insert'] loop
   if has_table_privilege('authenticated','public.'||tbl,perm) then
    select string_agg(quote_ident(attname),',' order by attnum) into cols
    from pg_attribute where attrelid=('public.'||tbl)::regclass and attnum>0 and not attisdropped
    and has_column_privilege('authenticated',attrelid,attnum,perm)
    and not(tbl='training_logs' and perm='insert' and attname in ('environment','session_kind'));
    execute format('revoke %s on public.%I from authenticated',perm,tbl);
    if cols is not null then execute format('grant %s(%s) on public.%I to authenticated',perm,cols,tbl);end if;
   end if;
  end loop;
 end loop;
end $fixture$;
revoke insert(environment,session_kind) on public.training_logs from authenticated;
-- The live parent diary setting is independent from the ranking setting.
create table public.diary_parent_grants(team_id uuid not null,athlete_id uuid not null,owner_id uuid not null default auth.uid(),primary key(team_id,athlete_id,owner_id));
alter table public.diary_parent_grants enable row level security;
revoke all on public.diary_parent_grants from public,anon,authenticated;
create function private.diary_guard_113(t uuid,a uuid) returns boolean
language sql stable security definer set search_path='' as $function$
 select public.is_team_coach(t) or exists (
 select from public.athletes x where x.team_id=t and x.id=a and
 (x.user_id=auth.uid() or (x.status='active' and exists (
 select from public.diary_parent_grants g join public.parent_links p using(team_id,athlete_id)
 where g.team_id=t and g.athlete_id=a and g.owner_id=x.user_id and p.parent_user_id=auth.uid()))))
$function$;
revoke all on function private.diary_guard_113(uuid,uuid) from public,anon;
grant execute on function private.diary_guard_113(uuid,uuid) to authenticated;
create policy diary_consent_required on public.training_logs as restrictive for select to authenticated using(private.diary_guard_113(team_id,athlete_id));
-- Match Supabase public schema default grants so the candidate must explicitly
-- close anon/authenticated rights while preserving the trusted server role.
alter default privileges for role postgres in schema public grant all on tables to anon,authenticated,service_role,postgres;
alter default privileges for role postgres in schema public grant all on sequences to anon,authenticated,service_role,postgres;
alter default privileges for role postgres in schema public grant execute on functions to anon,authenticated,service_role,postgres;
