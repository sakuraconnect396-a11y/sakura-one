-- Actual beta ONLY, as part of guarded initial migration. Fresh provider
-- extensions only; no existing schema, job, or caller grants changed.
-- Native rehearsals use the independent provider API fixture.
do $provider_before$ begin
 if exists(select from pg_extension where extname in ('pg_net','pg_cron'))
 or exists(select from pg_namespace where nspname in ('net','cron'))
 or not exists(select from pg_available_extension_versions where name='pg_net' and version='0.20.4')
 or not exists(select from pg_available_extension_versions where name='pg_cron' and version='1.6.4')
 then raise exception 'Push scheduler provider mismatch: before';end if;
end $provider_before$;
create extension pg_net with schema extensions version '0.20.4';
create extension pg_cron with schema pg_catalog version '1.6.4';
-- These schemas did not exist before this transaction. Remove their default
-- PUBLIC/app role access, preserving the operator and platform workers.
revoke all on schema net,cron from public,anon,authenticated,service_role;
revoke all on all tables in schema net,cron from public,anon,authenticated,service_role;
revoke all on all sequences in schema net,cron from public,anon,authenticated,service_role;
revoke all on all functions in schema net,cron from public,anon,authenticated,service_role;
grant usage on schema cron,net to postgres;
grant all privileges on all tables in schema cron to postgres;
do $provider_after$ begin
 if to_regclass('net.http_request_queue') is null or to_regclass('net._http_response') is null
 or to_regprocedure('net.http_post(text,jsonb,jsonb,jsonb,integer)') is null
 or to_regprocedure('cron.schedule(text,text,text)') is null
 or not has_function_privilege('postgres','net.http_post(text,jsonb,jsonb,jsonb,integer)','execute')
 or not has_function_privilege('postgres','cron.schedule(text,text,text)','execute')
 or exists(select from (values('anon'),('authenticated'),('service_role')) r(role_name)
 where has_schema_privilege(role_name,'net','USAGE') or has_schema_privilege(role_name,'cron','USAGE')
 or has_table_privilege(role_name,'net.http_request_queue','SELECT')
 or has_any_column_privilege(role_name,'net.http_request_queue','SELECT')
 or has_function_privilege(role_name,'net.http_post(text,jsonb,jsonb,jsonb,integer)','execute')
 or has_function_privilege(role_name,'cron.schedule(text,text,text)','execute'))
 then raise exception 'Push scheduler provider mismatch: after';end if;
 if exists(select from cron.job) or exists(select from net.http_request_queue) then raise exception 'Unexpected existing scheduler activity';end if;
end $provider_after$;
