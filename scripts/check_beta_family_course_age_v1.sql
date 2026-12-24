-- Read-only; no athlete records. Apply only after comparing migration history.
with col as (
 select a.attnum,a.atttypid from pg_catalog.pg_attribute a
 where a.attrelid=to_regclass('public.practice_week_090') and a.attname='age_band' and not a.attisdropped
), proc as (
 select p.* from pg_catalog.pg_proc p
 where p.oid=to_regprocedure('public.get_family_course_preference_for_coach_v1(uuid,uuid)')
)
select 'shared_age_band' as component,case
 when not exists(select 1 from col) then 'missing'
 when not exists(select 1 from col where atttypid='text'::regtype) then 'column_contract'
 when not (has_column_privilege('authenticated',to_regclass('public.practice_week_090'),'age_band','select') and has_column_privilege('authenticated',to_regclass('public.practice_week_090'),'age_band','update') and has_column_privilege('authenticated',to_regclass('public.practice_week_090'),'age_band','insert')) then 'missing_client_privilege'
 when has_column_privilege('anon',to_regclass('public.practice_week_090'),'age_band','select') then 'anonymous_select'
 else 'ok' end as result
union all
select 'coach_preference_read',case
 when not exists(select 1 from proc) then 'missing'
 when exists(select 1 from proc where has_function_privilege('anon',oid,'execute')) then 'anonymous_execute'
 when not exists(select 1 from proc where has_function_privilege('authenticated',oid,'execute')) then 'missing_client_execute'
 when not exists(select 1 from proc where prosecdef and provolatile='s' and prorettype='jsonb'::regtype and proargnames=array['p_team_id','p_athlete_id'] and proconfig @> array['search_path=""'])
 then 'function_contract'
 else 'ok' end;
