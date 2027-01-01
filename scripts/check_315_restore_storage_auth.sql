-- Aggregate only. Hashes represent bucket options and policy declarations, not member data.
with b as (
 select id, name, public, file_size_limit, allowed_mime_types from storage.buckets
), p as (
 select tablename, policyname, roles, cmd, permissive, qual, with_check from pg_policies where schemaname='storage' and tablename in ('buckets','objects')
)
select (select count(*) from b) buckets,(select count(*) from b where public) public_count,
 (select count(*) from storage.objects) objects,
 (select md5(coalesce(jsonb_agg(to_jsonb(b) order by id)::text,'[]')) from b) bucket_digest,
 (select count(*) from p) policies,
 (select md5(coalesce(jsonb_agg(to_jsonb(p) order by tablename,policyname)::text,'[]')) from p) policy_digest,
 (select count(*) from auth.identities i where not exists(select from auth.users u where u.id=i.user_id)) orphan_identities,
 (select count(*) from auth.sessions s where not exists(select from auth.users u where u.id=s.user_id)) orphan_sessions,
 (select count(*) from pg_class where relnamespace='storage'::regnamespace and relname in ('buckets','objects') and relrowsecurity) rls_enabled;
