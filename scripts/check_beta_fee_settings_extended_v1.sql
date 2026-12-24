-- Read-only supplemental readiness check. Run alongside check_beta_fee_enrollment_v1.sql.
with required(signature,input_names) as (values
 ('public.update_fee_course_price_v1(uuid,uuid,integer,integer)',array['p_team_id','p_course_id','p_expected_monthly_fee','p_monthly_fee']),
 ('public.set_fee_deadline_v1(uuid,text,text,integer,integer,jsonb)',array['p_team_id','p_payment_method','p_deadline_type','p_month_offset','p_deadline_day','p_expected']),
 ('public.confirm_sibling_fee_receipts_v1(uuid,jsonb)',array['p_team_id','p_bills']),
 ('public.set_fee_receipt_expected_v1(uuid,uuid,jsonb)',array['p_team_id','p_fee_id','p_expected'])
), checks as (
 select signature, case
  when p.oid is null then 'missing'
  when has_function_privilege('anon',p.oid,'execute') then 'anonymous_execute'
  when not has_function_privilege('authenticated',p.oid,'execute') then 'missing_client_execute'
  when p.proargnames is distinct from r.input_names or not p.prosecdef
   or p.prorettype <> (case when r.signature like 'public.set_fee_receipt_expected_v1%' or r.signature like 'public.confirm_sibling_fee_receipts_v1%' then 'boolean' else 'jsonb' end)::regtype or not coalesce(p.proconfig @> array['search_path=""'],false)
   then 'function_contract'
  else 'ok' end as result
 from required r left join pg_catalog.pg_proc p on p.oid=to_regprocedure(r.signature)
)
select signature,result from checks order by signature;
