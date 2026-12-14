-- Metadata only. Compare against the isolated legacy fixture, never application rows.
with relations as (
  select oid,relname::text as tbl from pg_catalog.pg_class
  where relnamespace='public'::regnamespace and relkind in ('r','p')
    and relname in ('athlete_fee_settings','athletes','competition_records','event_attendance',
      'fee_courses','fee_deadlines','monthly_fees','notifications','parent_links','team_events',
      'team_invites','team_members','teams','training_logs','training_menus','training_targets')
), clients(actor) as (values ('anon'::name),('authenticated'::name)),
items(tbl,category,item) as (
  select r.tbl,'constraints',jsonb_build_array(c.conname,pg_get_constraintdef(c.oid),
    c.convalidated,c.condeferrable,c.condeferred)
  from relations r join pg_catalog.pg_constraint c on c.conrelid=r.oid
  where c.contype in ('c','p','u','f','x')
  union all
  select r.tbl,'policies',jsonb_build_array(p.policyname,p.permissive,p.cmd,
    array(select role_name from unnest(p.roles) role_name order by role_name::text collate "C"),
    p.qual,p.with_check)
  from relations r join pg_catalog.pg_policies p on p.tablename=r.tbl and p.schemaname='public'
  union all
  select r.tbl,'defaults',jsonb_build_array(a.attname,pg_get_expr(d.adbin,d.adrelid))
  from relations r join pg_catalog.pg_attrdef d on d.adrelid=r.oid
    join pg_catalog.pg_attribute a on a.attrelid=r.oid and a.attnum=d.adnum
  union all
  select r.tbl,'column_access',jsonb_build_array(actor,a.attname,priv)
  from relations r join pg_catalog.pg_attribute a on a.attrelid=r.oid
    cross join clients cross join unnest(array['SELECT','INSERT','UPDATE','REFERENCES']) priv
  where a.attnum>0 and not a.attisdropped and has_column_privilege(actor,r.oid,a.attnum,priv)
  union all
  select r.tbl,'table_access',jsonb_build_array(actor,priv)
  from relations r cross join clients
    cross join unnest(array['SELECT','INSERT','UPDATE','DELETE','TRUNCATE','REFERENCES','TRIGGER']) priv
  where has_table_privilege(actor,r.oid,priv)
)
select category,count(*) as entries,
  encode(sha256(convert_to(string_agg(jsonb_build_array(tbl,item)::text,E'\n'
    order by tbl collate "C",item::text collate "C"),'UTF8')),'hex') as fingerprint
from items group by category order by category collate "C";
