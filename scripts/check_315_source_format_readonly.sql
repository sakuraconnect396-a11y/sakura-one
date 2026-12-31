-- Catalog only. A source match is not approval to run a migration.
with expected(signature,lf,crlf) as (values
  ('public.notify_attendance_change()','53fa0b0cfa28c5fcb6d8ec2a42f9fd0c5e073cd2e9af0752959115153565871a','2a844a2a6bffc115ca24e35938e169a86d6fc1e010f858a15fa500d0c0e09904'),
  ('public.notify_team_event()','fb0e96b281fd1d7412e0306e14a8ede70b769f0bcac624f310f1d9f5992fb4c7','14ec07f416bb92c03ab8e1872121e5e644281f20bdbf78efcc3528f0de35e083'),
  ('public.notify_training_menu()','83d13a877360b1567b8acb081636015f634211e28a31d13489642a225f44abaa','c971b5699aa2ff3f118d194a0d0d28e1a7658474e994880976c2dc5b8bb84e27'),
  ('public.update_attendance_time()','6052bdffca66037984cd3c327e52eb59560422630027af021773d13ea39f5cfd','30c22de9640f3020a349a47ee7916cb4cc56625f65b112c1494665882951af6b'),
  ('public.register_event_athletes(uuid,uuid,uuid[])','b2ea0c40dfe13a8918cf332b393f64098d6706fb0160d0cf034a8077f20374f5','0869078f820cdfcab3ffa20bfcd7176a0064499fc494670d40a9d22cbe53a1df')
), observed as (
  select e.*, p.oid, p.proowner, p.prosecdef, p.prorettype,
         encode(sha256(convert_to(p.prosrc,'UTF8')),'hex') as actual
  from expected e left join pg_catalog.pg_proc p on p.oid=pg_catalog.to_regprocedure(e.signature)
)
select signature, case when oid is null then 'missing' when actual=lf then 'LF'
  when actual=crlf then 'CRLF' else 'unknown' end as source_format,
  pg_get_userbyid(proowner)='postgres' as postgres_owner,
  prosecdef as definer, prorettype='trigger'::regtype as is_trigger,
  has_function_privilege('anon',oid,'execute') as anon_execute,
  has_function_privilege('authenticated',oid,'execute') as member_execute,
  exists(select from pg_catalog.pg_proc f cross join lateral
    aclexplode(coalesce(f.proacl,acldefault('f',f.proowner))) a
    where f.oid=observed.oid and a.grantee=0 and a.privilege_type='EXECUTE') as public_execute
from observed order by signature;
