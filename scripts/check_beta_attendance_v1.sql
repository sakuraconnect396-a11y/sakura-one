-- Read-only restore check. A schema-only restore can keep public wrappers
-- even when pg_dump did not include their private implementation functions.
with required(signature, callable) as (values
 ('sakura_private.submit_makeup(uuid,uuid,uuid,uuid)',true),
 ('sakura_private.decide_makeup(uuid,uuid,boolean)',true),
 ('public.submit_makeup_request(uuid,uuid,uuid,uuid)',true),
 ('public.decide_makeup_request(uuid,uuid,boolean)',true),
 ('sakura_private.check_practice_class_v1()',false),
 ('public.practice_roster_v1()',false)
), routines as (
 select signature,callable,to_regprocedure(signature) as proc from required
), triggers(rel, name, signature) as (values
 ('public.team_events','practice_roster_v1','public.practice_roster_v1()'),
 ('public.event_attendance','check_practice_class_v1','sakura_private.check_practice_class_v1()')
), issues as (
 select signature from routines
 where proc is null or has_function_privilege('anon',proc,'execute')
    or has_function_privilege('authenticated',proc,'execute') is distinct from callable
 union all
 select name from triggers t where not exists(
  select from pg_trigger g where g.tgrelid=to_regclass(t.rel) and g.tgname=t.name
    and g.tgfoid=to_regprocedure(t.signature) and g.tgenabled in ('O','A'))
 union all
 select 'private schema' where has_schema_privilege('authenticated',to_regnamespace('sakura_private'),'usage') is not true
)
select count(*) from issues;
