-- Run only on the restored catalog fixture. Leave all prior fingerprints unchanged.
begin;
insert into public.monthly_fees
  (id,team_id,athlete_id,billing_month,course_name,base_amount,discount_amount,payment_method)
values ('90000000-0000-0000-0000-000000000060','00000000-0000-0000-0000-000000000001',
        '20000000-0000-0000-0000-000000000001','2099-12-01','Recovery',12000,0,'cash');
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$
declare
  team constant uuid := '00000000-0000-0000-0000-000000000001';
  fee constant uuid := '90000000-0000-0000-0000-000000000060';
begin
  if has_function_privilege('anon','public.confirm_monthly_fees(uuid,uuid[])','EXECUTE')
     or has_function_privilege('anon','public.cancel_fee_confirmation(uuid,uuid)','EXECUTE') then
    raise exception 'Anonymous fee execution granted';
  end if;
  begin
    perform public.confirm_monthly_fees(team,array[fee]);
    raise exception 'Parent confirmed payment';
  exception when insufficient_privilege then
    if sqlerrm <> 'Access denied' then raise; end if;
  end;
  perform set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000001',true);
  begin
    perform public.confirm_monthly_fees(team,array[fee,fee]);
    raise exception 'Duplicate fee accepted after restore';
  exception when sqlstate '22023' then null;
  end;
  if public.confirm_monthly_fees(team,array[fee]) is distinct from 1 then
    raise exception 'First confirmation failed';
  end if;
  if public.confirm_monthly_fees(team,array[fee]) is distinct from 0 then
    raise exception 'Retry changed payment';
  end if;
  perform set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000003',true);
  begin
    perform public.cancel_fee_confirmation(team,fee);
    raise exception 'Parent cancelled payment';
  exception when insufficient_privilege then
    if sqlerrm <> 'Access denied' then raise; end if;
  end;
  perform set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000001',true);
  if public.cancel_fee_confirmation(team,fee) is distinct from true then
    raise exception 'Cancellation failed after restore';
  end if;
  if public.cancel_fee_confirmation(team,fee) is distinct from false then
    raise exception 'Cancellation retry changed payment';
  end if;
end $$;
rollback;
