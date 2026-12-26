-- Read-only release preflight. Does not query or modify any athlete records.
-- Verify the returned definition: require current active athlete+owner agreement
-- and matching parent link. Follow with isolated role tests before enabling.
select p.policyname,p.permissive,p.roles,p.cmd,p.qual,
 c.relrowsecurity,
 pg_get_functiondef(to_regprocedure('private.diary_guard_113(uuid,uuid)')) as guard_definition
from pg_policies p
join pg_namespace n on n.nspname=p.schemaname
join pg_class c on c.relnamespace=n.oid and c.relname=p.tablename
where p.schemaname='public' and p.tablename='training_logs'
 and p.policyname='diary_consent_required';
