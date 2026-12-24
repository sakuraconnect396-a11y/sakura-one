-- Read-only structural gate; neither the live catalog nor RLS behavior is assumed.
-- Review exact deployed function bodies separately and run isolated real Auth tests.
with required(name,args) as (values
 ('ranking_read_settings_v1','uuid'),
 ('ranking_set_visibility_v1','uuid,text,boolean'),
 ('ranking_own_consent_v1','uuid,uuid,text,boolean'),
 ('ranking_read_rows_v1','uuid,text,date,date,text,text,uuid'),
 ('ranking_consent_settings_v1','uuid,uuid'),
 ('ranking_event_options_v1','uuid,date,date')
), wanted as (
 select 'public'::text as schema_name,name,args,false as definer from required union all
 select 'private',name,args,true from required
), function_checks as (
 select schema_name||'.'||name||'('||args||')' as check_name,
 case when p.oid is null then 'missing'
 when has_function_privilege('anon',p.oid,'execute') then 'anonymous_execute'
 when not has_function_privilege('authenticated',p.oid,'execute') then 'missing_authenticated_execute'
 when p.prosecdef is distinct from w.definer or not coalesce(p.proconfig @> array['search_path=""'],false) then 'unsafe_contract'
 else 'ok' end as result
 from wanted w left join pg_proc p on p.oid=to_regprocedure(schema_name||'.'||name||'('||args||')')
), table_checks as (
 select 'public.'||wanted.name as check_name,
 case when c.oid is null then 'missing' when not c.relrowsecurity then 'rls_off'
 when has_table_privilege('anon',c.oid,'SELECT, INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER') or
 has_table_privilege('authenticated',c.oid,'SELECT, INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER') or
 has_any_column_privilege('anon',c.oid,'SELECT, INSERT, UPDATE, REFERENCES') or
 has_any_column_privilege('authenticated',c.oid,'SELECT, INSERT, UPDATE, REFERENCES') then 'direct_access'
 else 'ok' end as result
 from (values ('team_ranking_visibility_v1'),('team_ranking_consent_v1')) wanted(name)
 left join pg_class c on c.oid=to_regclass('public.'||wanted.name)
), legacy_checks as (
 select n.nspname||'.'||p.proname||'('||oidvectortypes(p.proargtypes)||')' as check_name,
 case when oidvectortypes(p.proargtypes)<>'uuid, date, date, text, text, uuid' then 'unreviewed_overload'
 when has_function_privilege('anon',p.oid,'execute') or has_function_privilege('authenticated',p.oid,'execute') then 'legacy_execute'
 else 'ok' end as result
 from pg_proc p join pg_namespace n on n.oid=p.pronamespace
 where n.nspname in ('public','private') and p.proname='shared_distance_ranking'
), triggers as (
 select wanted.name as check_name,
 case when t.oid is null then 'missing' when t.tgenabled not in ('O','A') then 'disabled' else 'ok' end as result
 from (values
 ('team_members','ranking_visibility_member_delete_v1'),('team_members','ranking_visibility_member_update_v1'),
 ('parent_links','ranking_visibility_link_delete_v1'),('parent_links','ranking_visibility_link_update_v1'),
 ('athletes','ranking_visibility_athlete_update_v1')) wanted(relation,name)
 left join pg_trigger t on t.tgrelid=to_regclass('public.'||wanted.relation) and t.tgname=wanted.name and not t.tgisinternal
), checks as (select * from function_checks union all select * from table_checks union all select * from legacy_checks union all select * from triggers)
select check_name,result from checks order by check_name;
