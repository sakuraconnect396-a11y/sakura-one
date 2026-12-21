-- Read-only catalog check for the incremental beta monthly-fee rollout.
-- No app rows, RPC invocation, or changes. See docs/sibling-fees-codex-integration-v1.md.
with required(stage, signature, input_names, client_execute) as (values
  ('base','public.get_sibling_fee_settings_v1(uuid)',null::text[],true),
  ('base','public.set_sibling_fee_settings_v1(uuid,bigint,boolean,jsonb,jsonb)',null,true),
  ('base','public.preview_monthly_fees_v1(uuid,date)',null,true),
  ('base','public.confirm_monthly_fee_issuance_v1(uuid,date,text,uuid)',null,true),
  ('base','public.get_monthly_fee_issuance_v1(uuid,uuid)',null,true),
  ('enrollment','public.get_fee_enrollment_v1(uuid,uuid)',
    array['p_team_id','p_athlete_id'],true),
  ('enrollment','public.create_fee_course_v1(uuid,uuid,text,integer)',
    array['p_team_id','p_course_id','p_name','p_monthly_fee'],true),
  ('enrollment','public.save_fee_enrollment_v1(uuid,uuid,uuid,text,jsonb)',
    array['p_team_id','p_athlete_id','p_course_id','p_payment_method','p_expected'],true),
  ('enrollment','sakura_sibling_fee_v1.lock_enrollment(uuid)',array['p_team_id'],false)
), checks as (
  select stage, signature, case
    when p.oid is null then 'missing'
    when has_function_privilege('anon',p.oid,'execute') then 'anonymous_execute'
    when has_function_privilege('authenticated',p.oid,'execute') is distinct from r.client_execute
      then 'unexpected_client_execute'
    when r.input_names is not null and p.proargnames is distinct from r.input_names then 'input_names'
    when stage='enrollment' and
         (p.prosecdef is distinct from r.client_execute or
          p.prorettype is distinct from (case when r.client_execute then 'jsonb'::regtype else 'void'::regtype end)::oid)
      then 'function_contract'
    else 'ok'
  end as result
  from required r left join pg_catalog.pg_proc p on p.oid=to_regprocedure(r.signature)
), summary as (
  select case
    when not has_schema_privilege('authenticated','public','usage')
      or bool_or(stage='base' and result<>'ok') then 'base_not_ready'
    when bool_and(result='ok') then 'enrollment_catalog_ready'
    when bool_and(result='missing') filter(where stage='enrollment') then 'enrollment_absent'
    else 'enrollment_incomplete_or_unsafe'
  end as status
  from checks
)
select status, stage, signature, result from summary cross join checks order by stage, signature;
