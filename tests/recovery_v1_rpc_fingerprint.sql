-- Disposable catalog fixture only. A shape check cannot detect a replaced RPC
-- with its original signature, or changes to fee receipts.
with routines as (
  select p.oid,p.proowner,p.proacl
  from pg_catalog.pg_proc p where p.oid in (
    'public.accept_invite(uuid)'::regprocedure,
    'public.cancel_fee_confirmation(uuid,uuid)'::regprocedure,
    'public.confirm_monthly_fees(uuid,uuid[])'::regprocedure
  )
)
select md5(jsonb_build_array(
  (select jsonb_agg(jsonb_build_array(pg_get_functiondef(oid),proowner,proacl,
     has_function_privilege('anon',oid,'EXECUTE'),
     has_function_privilege('authenticated',oid,'EXECUTE')) order by oid) from routines),
  (select jsonb_agg(to_jsonb(f) order by id) from public.monthly_fees f),
  (select jsonb_agg(to_jsonb(i) order by id) from public.team_invites i),
  (select jsonb_agg(to_jsonb(m) order by team_id,user_id,role) from public.team_members m),
  (select jsonb_agg(to_jsonb(l) order by team_id,athlete_id,parent_user_id) from public.parent_links l),
  (select jsonb_agg(to_jsonb(a) order by id) from public.athletes a)
)::text);
