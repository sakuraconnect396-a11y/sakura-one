-- Read-only catalog preflight for operator. Inspect output and compare exact
-- predicate with draft; the mere existence of a column is not authorization.
select c.relrowsecurity, p.polname, p.polpermissive, p.polcmd,
       pg_get_expr(p.polqual,p.polrelid) as using_expression,
       pg_get_expr(p.polwithcheck,p.polrelid) as check_expression,
       p.polroles
from pg_class c join pg_namespace n on n.oid=c.relnamespace
join pg_policy p on p.polrelid=c.oid
where n.nspname='public' and c.relname='team_notes_052'
order by p.polname;
select column_name,is_nullable,column_default
from information_schema.columns
where table_schema='public' and table_name='team_notes_052' and column_name='audience';
select grantee,privilege_type,column_name
from information_schema.column_privileges
where table_schema='public' and table_name='team_notes_052' and column_name='audience';
select p.proname, p.prosecdef, pg_get_functiondef(p.oid),
       has_function_privilege('anon',p.oid,'EXECUTE') as anon_execute,
       has_function_privilege('authenticated',p.oid,'EXECUTE') as authenticated_execute
from pg_proc p join pg_namespace n on n.oid=p.pronamespace
where n.nspname='public' and p.proname='team_note_audience_ready_v1';

-- Structural result only. Compare full policy/constraint/trigger definitions and
-- execute real Auth tests in isolated restore before any live activation.
with rel as (select to_regclass('public.team_notes_052') as oid),
 checks as (
 select 'RLS' as check_name,coalesce((select relrowsecurity from pg_class where oid=rel.oid),false) as ok from rel
 union all select 'audience required text',exists(select 1 from pg_attribute a where a.attrelid=rel.oid and a.attname='audience' and a.attnotnull and not a.attisdropped and a.atttypid='text'::regtype) from rel
 union all select 'audience check',exists(select 1 from pg_constraint k where k.conrelid=rel.oid and k.conname='team_notes_052_audience_v1' and k.contype='c' and k.convalidated) from rel
 union all select 'restrictive select',exists(select 1 from pg_policy p where p.polrelid=rel.oid and p.polname='notes_audience_guard_v1' and not p.polpermissive and p.polcmd='r' and p.polqual is not null and (select oid from pg_roles where rolname='authenticated')=any(p.polroles)) from rel
 union all select 'coach recheck trigger',exists(select 1 from pg_trigger t where t.tgrelid=rel.oid and t.tgname='recheck_team_note_coach_052' and t.tgenabled in ('O','A') and not t.tgisinternal) from rel
 union all select 'revision trigger',exists(select 1 from pg_trigger t where t.tgrelid=rel.oid and t.tgname='bump_team_note_revision_052' and t.tgenabled in ('O','A') and not t.tgisinternal) from rel
 union all select 'no anonymous access',coalesce(not has_table_privilege('anon',rel.oid,'SELECT, INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER') and not has_any_column_privilege('anon',rel.oid,'SELECT, INSERT, UPDATE, REFERENCES'),false) from rel
 union all select 'no delete or broad insert/update',coalesce(not has_table_privilege('authenticated',rel.oid,'INSERT, UPDATE, DELETE, TRUNCATE'),false) from rel
 union all select 'audience write columns',coalesce((select has_column_privilege('authenticated',a.attrelid,a.attnum,'INSERT') and has_column_privilege('authenticated',a.attrelid,a.attnum,'UPDATE') from pg_attribute a where a.attrelid=rel.oid and a.attname='audience' and not a.attisdropped),false) from rel
 union all select 'readiness function',exists(select 1 from pg_proc p where p.oid=to_regprocedure('public.team_note_audience_ready_v1()') and not p.prosecdef and p.prorettype='boolean'::regtype and coalesce(p.proconfig @> array['search_path=""'],false) and not has_function_privilege('anon',p.oid,'execute') and has_function_privilege('authenticated',p.oid,'execute'))
 )
select check_name,case when ok then 'ok' else 'missing_or_unsafe' end as result from checks order by check_name;
