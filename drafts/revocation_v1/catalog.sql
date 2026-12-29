-- Metadata only. Run with search_path public, pg_catalog on PostgreSQL 17.
with ns as (
 select oid,nspname,nspacl from pg_namespace where nspname !~ '^(pg_|information_schema$)'
 and nspname not in ('extensions','auth','vault','realtime','supabase_functions','supabase_migrations',
 'graphql','graphql_public','net','cron','pgbouncer','pgsodium','pgsodium_masks')
), rel as (
 select c.*,n.nspname from pg_class c join ns n on c.relnamespace=n.oid
 where relkind in ('r','p','v','m') and (nspname<>'storage' or relname in ('objects','buckets'))
), entries(v) as (
 select jsonb_build_array('schema',nspname,nspacl) from ns
 union all select jsonb_build_array('relation',nspname,relname,relkind,relowner::regrole::text,
 relrowsecurity,relforcerowsecurity,relacl,reloptions,
 case when relkind in ('v','m') then pg_get_viewdef(oid) end) from rel
 union all select jsonb_build_array('column',nspname,relname,attname,attnum,format_type(atttypid,atttypmod),
 attnotnull,attgenerated,attacl) from rel join pg_attribute on attrelid=rel.oid where attnum>0 and not attisdropped
 union all select jsonb_build_array('policy',p) from pg_policies p join ns on p.schemaname=ns.nspname
 union all select jsonb_build_array('constraint',nspname,relname,conname,pg_get_constraintdef(k.oid))
 from rel join pg_constraint k on conrelid=rel.oid
 union all select jsonb_build_array('trigger',nspname,relname,tgenabled,pg_get_triggerdef(t.oid))
 from rel join pg_trigger t on tgrelid=rel.oid where not tgisinternal
 union all select jsonb_build_array('routine',nspname,proname,proacl,proowner::regrole::text,
 pg_get_functiondef(p.oid)) from pg_proc p join ns on pronamespace=ns.oid
 where prokind in ('f','p') and nspname<>'storage'
 union all select jsonb_build_array('bucket',id,public) from storage.buckets
 where id in ('sakura-albums','sakura-album-photos-v3','sakura-note-images-v1')
 union all select jsonb_build_array('role',rolname,rolsuper,rolbypassrls,rolinherit,
 array(select r.rolname from pg_roles r where pg_has_role(u.oid,r.oid,'MEMBER') order by 1))
 from pg_roles u where rolname in ('anon','authenticated','service_role')
)
select encode(sha256(convert_to(string_agg(v::text,E'\n' order by v::text collate "C"),'UTF8')),'hex') as fingerprint from entries
