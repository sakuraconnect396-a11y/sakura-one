-- Metadata only. Run separately on each target. No application rows or RPC calls.
begin read only;
set local search_path = public, pg_catalog;
select c.relname, c.relkind, c.relrowsecurity, c.reloptions, a.attname,
       format_type(a.atttypid,a.atttypmod) as column_type,
       has_column_privilege('anon',c.oid,a.attnum,'select') as anonymous_read,
       has_column_privilege('authenticated',c.oid,a.attnum,'select') as member_read,
       has_column_privilege('authenticated',c.oid,a.attnum,'update') as member_update
from pg_class c join pg_attribute a on a.attrelid=c.oid and a.attnum>0 and not a.attisdropped
where c.relnamespace='public'::regnamespace and c.relname in
 ('athletes','parent_links','team_members','team_invites','training_logs','monthly_fees',
  'monthly_fee_status','athlete_fee_settings','fee_courses','fee_deadlines')
order by c.relname,a.attnum;
select tablename,policyname,permissive,roles,cmd,qual,with_check from pg_policies
where schemaname='public' and tablename in
 ('athletes','parent_links','team_members','team_invites','training_logs','monthly_fees',
  'athlete_fee_settings','fee_courses','fee_deadlines') order by 1,2;
select oid::regprocedure,prosecdef,has_function_privilege('anon',oid,'execute') as anonymous_execute,
       has_function_privilege('authenticated',oid,'execute') as member_execute,
       has_function_privilege('service_role',oid,'execute') as server_execute
from pg_proc where pronamespace='public'::regnamespace and
 (proname like '%chat_push%v1' or proname in
 ('accept_invite','create_invite','revoke_invite','confirm_monthly_fees','cancel_fee_confirmation',
  'get_fee_summary','generate_monthly_fees','can_manage_attendance','claim_push_deliveries'))
order by proname;
select pg_get_functiondef('public.can_manage_attendance(uuid,uuid)'::regprocedure);
rollback;
