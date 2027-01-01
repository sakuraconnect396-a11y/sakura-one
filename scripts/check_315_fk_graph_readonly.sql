-- Catalog only. Edges use 1-based row numbers within this result.
with t as (
 select c.oid,n.nspname||'.'||c.relname name,c.relrowsecurity r
 from pg_class c join pg_namespace n on n.oid=c.relnamespace
 where c.relkind in ('r','p') and (n.nspname in ('public','private','sakura_sibling_fee_v1')
 or n.nspname in ('auth','storage'))
), a as (select *,row_number() over(order by name collate "C") i from t)
select string_agg(concat_ws('|',name,
 coalesce((select string_agg(attname,',' order by ord) from pg_constraint k cross join lateral unnest(k.conkey) with ordinality u(num,ord) join pg_attribute on attrelid=k.conrelid and attnum=num where k.conrelid=a.oid and contype='p'),''),
 r::int,(select count(*) from pg_policy where polrelid=a.oid),
 (select count(*) from pg_trigger where tgrelid=a.oid and not tgisinternal),
 (select count(*) from pg_constraint where conrelid=a.oid),
 (select count(*) from pg_constraint where conrelid=a.oid and not convalidated),
 coalesce((select string_agg(distinct coalesce(b.i::text,'OUT'),',' order by coalesce(b.i::text,'OUT')) from pg_constraint k left join a b on b.oid=k.confrelid where k.conrelid=a.oid and contype='f'),''),
 coalesce((select string_agg(s.relname,',') from pg_depend d join pg_class s on d.objid=s.oid and s.relkind='S' where d.classid='pg_class'::regclass and d.refclassid=d.classid and d.refobjid=a.oid and d.deptype in ('a','i')),'')),E'\n' order by i) as inventory from a;

-- Managed Auth tables with RLS off. Check grants independently.
select r,has_schema_privilege(r,'auth','usage') as usage,count(*) as rls_off,count(*) filter(where has_table_privilege(r,c.oid,'select,insert,update,delete') or has_any_column_privilege(r,c.oid,'select,insert,update')) as grants from pg_class c cross join unnest(array['anon','authenticated']) r where c.relnamespace='auth'::regnamespace and c.relkind='r' and not c.relrowsecurity group by r;
