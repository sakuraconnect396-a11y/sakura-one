-- Isolated candidate. Existing confirm_monthly_fees / cancel_fee_confirmation
-- remain unchanged for old clients. New receipt UI checks the exact row atomically.
begin;
create function public.set_fee_receipt_expected_v1(
 p_team_id uuid,p_fee_id uuid,p_expected jsonb)
returns boolean language plpgsql security definer set search_path = '' as $$
declare
 v_bill public.monthly_fees%rowtype;
 v_expected record;
begin
 if auth.uid() is null or not coalesce(public.is_team_coach(p_team_id),false) then
  raise exception 'Access denied' using errcode='42501';
 end if;
 -- Coordinate with membership removal during a concurrent receipt update.
 perform 1 from public.team_members m
 where m.team_id=p_team_id and m.user_id=auth.uid() and m.role='coach' for share;
 if not found then raise exception 'Access denied' using errcode='42501'; end if;
 if p_expected is null or jsonb_typeof(p_expected) <> 'object'
    or not (p_expected ?& array['athlete_id','billing_month','course_name','amount','payment_method','payment_status','paid_at'])
    or coalesce(p_expected->>'payment_status','') not in ('paid','unpaid') then
  raise exception 'Invalid expected receipt' using errcode='22023';
 end if;
 select * into v_expected from jsonb_to_record(p_expected) as e(
  athlete_id uuid,billing_month date,course_name text,amount integer,
  payment_method text,payment_status text,paid_at timestamptz);
 select * into v_bill from public.monthly_fees
 where team_id=p_team_id and id=p_fee_id for update;
 if not found or v_bill.athlete_id is distinct from v_expected.athlete_id
   or v_bill.billing_month is distinct from v_expected.billing_month
   or v_bill.course_name is distinct from v_expected.course_name
   or v_bill.amount is distinct from v_expected.amount
   or v_bill.payment_method is distinct from v_expected.payment_method
   or v_bill.payment_status is distinct from v_expected.payment_status
   or v_bill.paid_at is distinct from v_expected.paid_at then
  raise exception 'Receipt changed since confirmation' using errcode='PT409';
 end if;
 if v_bill.payment_status='unpaid' then
  update public.monthly_fees set payment_status='paid',paid_at=statement_timestamp(),confirmed_by=auth.uid()
  where team_id=p_team_id and id=p_fee_id;
 else
  update public.monthly_fees set payment_status='unpaid',paid_at=null,confirmed_by=null
  where team_id=p_team_id and id=p_fee_id;
 end if;
 if not coalesce(public.is_team_coach(p_team_id),false) then
  raise exception 'Access denied' using errcode='42501';
 end if;
 return true;
end;
$$;
revoke all on function public.set_fee_receipt_expected_v1(uuid,uuid,jsonb) from public,anon,authenticated;
grant execute on function public.set_fee_receipt_expected_v1(uuid,uuid,jsonb) to authenticated;
-- Exactly one explicitly configured pair, one month and one payment method.
-- Both row locks and writes belong to this transaction; a conflict on either
-- member rolls back both. This does not change the legacy single-receipt RPC.
create function public.confirm_sibling_fee_receipts_v1(p_team_id uuid,p_bills jsonb)
returns boolean language plpgsql security definer set search_path = '' as $$
declare
 v_inputs uuid[];
 v_pairs jsonb;
 v_rows public.monthly_fees[];
 v_bill public.monthly_fees%rowtype;
 v_input jsonb;
begin
 if auth.uid() is null or not coalesce(public.is_team_coach(p_team_id),false) then
  raise exception 'Access denied' using errcode='42501';
 end if;
 perform 1 from public.team_members m
 where m.team_id=p_team_id and m.user_id=auth.uid() and m.role='coach' for share;
 if not found then raise exception 'Access denied' using errcode='42501'; end if;
 if jsonb_typeof(p_bills) is distinct from 'array' then
  raise exception 'Invalid pair' using errcode='22023';
 end if;
 if jsonb_array_length(p_bills)<>2 or exists(
  select 1 from jsonb_array_elements(p_bills) b
  where jsonb_typeof(b) is distinct from 'object' or b->>'id' is null
   or jsonb_typeof(b->'expected') is distinct from 'object'
   or b->'expected'->>'payment_status' is distinct from 'unpaid'
 ) then raise exception 'Invalid pair' using errcode='22023'; end if;
 select array_agg((b->>'id')::uuid order by (b->>'id')::uuid) into v_inputs
 from jsonb_array_elements(p_bills) b;
 if v_inputs[1]=v_inputs[2] then raise exception 'Duplicate fee' using errcode='22023'; end if;
 -- Pair settings writers take this row lock before invoice operations.
 select s.pairs into v_pairs from sakura_sibling_fee_v1.settings s
 where s.team_id=p_team_id for share;
 if not found then raise exception 'Pair missing' using errcode='PT409'; end if;
 v_rows := array[]::public.monthly_fees[];
 for v_bill in select * from public.monthly_fees f
  where f.team_id=p_team_id and f.id=any(v_inputs) order by f.id for update
 loop
  v_rows := array_append(v_rows,v_bill);
 end loop;
 if cardinality(v_rows)<>2 then raise exception 'Bills changed' using errcode='PT409'; end if;
 if (v_rows[1]).athlete_id=(v_rows[2]).athlete_id
  or (v_rows[1]).billing_month is distinct from (v_rows[2]).billing_month
  or (v_rows[1]).payment_method is distinct from (v_rows[2]).payment_method
  or (v_rows[1]).payment_method not in ('bank','cash')
  or exists(select 1 from unnest(v_rows) b where b.payment_status<>'unpaid' or b.paid_at is not null or b.amount<=0)
  or not exists(select 1 from jsonb_to_recordset(v_pairs) p(athlete_a uuid,athlete_b uuid)
   where least(p.athlete_a,p.athlete_b)=least((v_rows[1]).athlete_id,(v_rows[2]).athlete_id)
     and greatest(p.athlete_a,p.athlete_b)=greatest((v_rows[1]).athlete_id,(v_rows[2]).athlete_id))
 then raise exception 'Sibling receipt changed' using errcode='PT409'; end if;
 foreach v_bill in array v_rows loop
  select b into v_input from jsonb_array_elements(p_bills) b where (b->>'id')::uuid=v_bill.id;
  if not public.set_fee_receipt_expected_v1(p_team_id,v_bill.id,v_input->'expected') then
   raise exception 'Receipt unconfirmed' using errcode='PT409';
  end if;
 end loop;
 return true;
end;
$$;
revoke all on function public.confirm_sibling_fee_receipts_v1(uuid,jsonb) from public,anon,authenticated;
grant execute on function public.confirm_sibling_fee_receipts_v1(uuid,jsonb) to authenticated;
commit;
