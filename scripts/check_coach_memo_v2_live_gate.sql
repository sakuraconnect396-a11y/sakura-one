-- Read-only catalog: only run against explicitly verified sakura-one-beta.
-- Does not read member/session data or apply any SQL draft. Does not prove backup exists.
select current_setting('server_version') as version,
 to_regclass('private.coach_lesson_bookings_v1')::text as v1_table,
 to_regclass('private.coach_lesson_bookings_v2')::text as v2_table,
 to_regprocedure('public.coach_lesson_bookings_read_v2(uuid,uuid,timestamp with time zone,timestamp with time zone)')::text as v2_read,
 to_regprocedure('public.coach_lesson_booking_read_one_v2(uuid,uuid)')::text as v2_one,
 to_regprocedure('public.coach_lesson_booking_write_v2(uuid,uuid,text,integer,uuid,jsonb,text,text,integer,text)')::text as v2_write;
with deps as (
 select n.nspname,c.relname,c.relrowsecurity,c.relforcerowsecurity,
   jsonb_agg(jsonb_build_object('name',a.attname,'type',format_type(a.atttypid,a.atttypmod),'not_null',a.attnotnull) order by a.attnum)
   filter (where a.attname in ('id','team_id','user_id','role','status','name','not_after')) columns
 from pg_class c join pg_namespace n on n.oid=c.relnamespace join pg_attribute a on a.attrelid=c.oid and a.attnum>0 and not a.attisdropped
 where (n.nspname,c.relname) in (('public','teams'),('public','athletes'),('public','team_members'),('auth','sessions'))
 group by n.nspname,c.relname,c.relrowsecurity,c.relforcerowsecurity),
 cons as (select n.nspname,c.relname,k.contype,pg_get_constraintdef(k.oid,true) definition from pg_constraint k join pg_class c on k.conrelid=c.oid join pg_namespace n on c.relnamespace=n.oid where (n.nspname,c.relname) in (('public','teams'),('public','athletes'),('public','team_members'),('auth','sessions')) and k.contype in ('p','u','f','c')),
 priv as (select n.nspname,has_schema_privilege('authenticated',n.oid,'USAGE') authenticated_usage,has_schema_privilege('anon',n.oid,'USAGE') anon_usage,has_schema_privilege('authenticated',n.oid,'CREATE') authenticated_create,has_schema_privilege('anon',n.oid,'CREATE') anon_create from pg_namespace n where n.nspname in ('public','private','auth')),
 func as (select n.nspname,p.proname,pg_get_function_identity_arguments(p.oid) args,p.prosecdef,p.provolatile,pg_get_userbyid(p.proowner) owner from pg_proc p join pg_namespace n on n.oid=p.pronamespace where n.nspname='auth' and p.proname in ('jwt','uid'))
select jsonb_build_object('dependencies',(select jsonb_agg(to_jsonb(deps)) from deps),'constraints',(select jsonb_agg(to_jsonb(cons)) from cons),'schema_privileges',(select jsonb_agg(to_jsonb(priv)) from priv),'functions',(select jsonb_agg(to_jsonb(func)) from func)) as catalog;
