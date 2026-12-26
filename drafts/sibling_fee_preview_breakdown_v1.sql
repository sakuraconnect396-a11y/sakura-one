-- Candidate only: apply after sibling_fee_issue_v1.sql in an isolated database.
-- Extend the existing preview response without changing the issuance plan/hash.
begin;
create or replace function public.preview_monthly_fees_v1(p_team_id uuid,p_billing_month date)
returns jsonb language plpgsql stable security definer set search_path = '' as $$
declare
  v_plan jsonb;
  v_breakdown jsonb;
  v_coverage jsonb;
begin
  if auth.uid() is null or not public.is_team_coach(p_team_id) then
    raise exception 'Access denied' using errcode = '42501';
  end if;
  perform sakura_sibling_fee_v1.validate_preview_month(p_billing_month);
  v_plan := sakura_sibling_fee_v1.issuance_plan(p_team_id,p_billing_month);
  -- Aggregate exactly the rows covered by the existing snapshot; no identities
  -- or unissued account information are sent to the client.
  select coalesce(jsonb_agg(to_jsonb(g) order by g.payment_method,g.due_date nulls last),'[]'::jsonb)
  into v_breakdown
  from (
    select r.payment_method,r.due_date,count(*) as count,
      sum(r.base_amount::bigint-r.discount_amount) as amount
    from jsonb_to_recordset(v_plan->'rows') r(
      payment_method text,due_date date,base_amount integer,discount_amount integer)
    group by r.payment_method,r.due_date
  ) g;
  -- Active athletes without a bill or a usable course are not automatically
  -- charged. Report their count so the coach can distinguish them from zero
  -- new invoices. An already issued invoice is never an omitted athlete.
  select jsonb_build_object(
    'unassigned_count',count(*) filter(where c.id is null),
    'inactive_course_count',count(*) filter(where c.id is not null and not c.active))
  into v_coverage
  from public.athletes a
  left join public.athlete_fee_settings s on s.team_id=a.team_id and s.athlete_id=a.id
  left join public.fee_courses c on c.team_id=s.team_id and c.id=s.course_id
  where a.team_id=p_team_id and a.status='active'
    and not exists(select 1 from public.monthly_fees f where f.team_id=a.team_id
      and f.athlete_id=a.id and f.billing_month=p_billing_month);
  return (v_plan - 'rows') || jsonb_build_object('payment_breakdown',v_breakdown,'coverage',v_coverage);
end;
$$;
revoke all on function public.preview_monthly_fees_v1(uuid,date) from public,anon,authenticated;
grant execute on function public.preview_monthly_fees_v1(uuid,date) to authenticated;
commit;
