-- Run only on the restored catalog fixture. Leave all prior fingerprints unchanged.
begin;
insert into public.athletes(id,team_id,status,name,event,grade)
values ('20000000-0000-0000-0000-000000000061','00000000-0000-0000-0000-000000000001',
        'active','Synthetic unrelated','100m','中1');
insert into public.monthly_fees
  (id,team_id,athlete_id,billing_month,course_name,base_amount,discount_amount,payment_method)
values ('90000000-0000-0000-0000-000000000060','00000000-0000-0000-0000-000000000001',
        '20000000-0000-0000-0000-000000000001','2099-12-01','Recovery',12000,0,'cash'),
       ('90000000-0000-0000-0000-000000000061','00000000-0000-0000-0000-000000000001',
        '20000000-0000-0000-0000-000000000061','2099-12-01','Other',9000,0,'cash');
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$
declare
  team constant uuid := '00000000-0000-0000-0000-000000000001';
  fee constant uuid := '90000000-0000-0000-0000-000000000060';
begin
  if not exists(select 1 from public.monthly_fees where id=fee and amount=12000 and payment_status='unpaid')
     or exists(select 1 from public.monthly_fees where id='90000000-0000-0000-0000-000000000061') then
    raise exception 'Restored parent fee visibility mismatch';
  end if;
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
  if not exists(select 1 from public.monthly_fees where id=fee and payment_status='paid') then
    raise exception 'Confirmed fee not visible to linked parent';
  end if;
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
reset role;
delete from public.parent_links
 where team_id='00000000-0000-0000-0000-000000000001'
   and athlete_id='20000000-0000-0000-0000-000000000001'
   and parent_user_id='10000000-0000-0000-0000-000000000003';
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$
begin
  if exists(select 1 from public.monthly_fees where id='90000000-0000-0000-0000-000000000060') then
    raise exception 'Unlinked parent retained fee visibility';
  end if;
end $$;
rollback;
