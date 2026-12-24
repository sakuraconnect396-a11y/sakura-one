-- Beta-only: fresh http1.6/pg_cron1.6.4 only, no pg_net or request queue.
-- Never widen access or change existing extension objects.
do $provider_before$ begin
 if exists(select from pg_extension where extname in ('http','pg_net','pg_cron'))
 or exists(select from pg_namespace where nspname in ('net','cron'))
 or not exists(select from pg_available_extension_versions where name='http' and version='1.6')
 or not exists(select from pg_available_extension_versions where name='pg_cron' and version='1.6.4')
 then raise exception 'Push HTTP provider mismatch: before';end if;
end $provider_before$;
create extension http with schema extensions version '1.6';
create extension pg_cron with schema pg_catalog version '1.6.4';
-- Only the newly installed, extension-owned HTTP routines, not all existing
-- functions in extensions (which include unrelated crypto).
do $privileges$ declare r record;begin
 for r in
  select n.nspname,p.proname,pg_get_function_identity_arguments(p.oid) args from pg_proc p join pg_namespace n on n.oid=p.pronamespace
  join pg_depend d on d.classid='pg_proc'::regclass and d.objid=p.oid and d.deptype='e'
  join pg_extension e on d.refclassid='pg_extension'::regclass and d.refobjid=e.oid and e.extname='http'
 loop
  execute format('revoke all on function %I.%I(%s) from public,anon,authenticated,service_role',r.nspname,r.proname,r.args);
  execute format('grant execute on function %I.%I(%s) to postgres',r.nspname,r.proname,r.args);
 end loop;
end $privileges$;
revoke all on schema cron from public,anon,authenticated,service_role;
revoke all on all tables in schema cron from public,anon,authenticated,service_role;
revoke all on all sequences in schema cron from public,anon,authenticated,service_role;
revoke all on all functions in schema cron from public,anon,authenticated,service_role;
grant usage on schema cron to postgres;
grant all privileges on all tables in schema cron to postgres;
grant execute on function cron.schedule(text,text,text) to postgres;
do $provider_after$ declare blocked text;begin
 if to_regprocedure('extensions.http(extensions.http_request)') is null
 or to_regprocedure('extensions.http_set_curlopt(character varying,character varying)') is null
 or to_regprocedure('extensions.http_reset_curlopt()') is null
 or to_regprocedure('extensions.http_header(character varying,character varying)') is null
 or to_regprocedure('cron.schedule(text,text,text)') is null
 then raise exception 'Push HTTP provider mismatch: required API';end if;
 select string_agg(p.proname||':'||role_name,',' order by p.proname,role_name) into blocked
 from pg_proc p join pg_depend d on d.classid='pg_proc'::regclass and d.objid=p.oid and d.deptype='e'
 join pg_extension e on d.refclassid='pg_extension'::regclass and d.refobjid=e.oid and e.extname='http'
 cross join (values('anon'),('authenticated'),('service_role')) r(role_name)
 where has_function_privilege(role_name,p.oid,'execute');
 if blocked is not null then raise exception 'Push HTTP provider mismatch: browser grants %',left(blocked,350);end if;
 if not has_function_privilege('postgres','extensions.http(extensions.http_request)','execute')
 or not has_function_privilege('postgres','extensions.http_set_curlopt(character varying,character varying)','execute')
 or not has_function_privilege('postgres','extensions.http_reset_curlopt()','execute')
 or not has_function_privilege('postgres','extensions.http_header(character varying,character varying)','execute')
 or not has_function_privilege('postgres','cron.schedule(text,text,text)','execute')
 then raise exception 'Push HTTP provider mismatch: operator grants';end if;
 if exists(select from (values('anon'),('authenticated'),('service_role')) r(role_name)
 where has_schema_privilege(role_name,'cron','USAGE') or has_function_privilege(role_name,'cron.schedule(text,text,text)','execute'))
 then raise exception 'Push HTTP provider mismatch: cron grants';end if;
 if exists(select from cron.job) then raise exception 'Unexpected existing scheduler activity';end if;
end $provider_after$;
