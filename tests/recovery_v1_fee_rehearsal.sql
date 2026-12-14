-- Inside the rollback-only beta rehearsal. Use the athlete just linked by
-- recovery_beta_invite_access.sql so both RPCs change state in one transaction.
insert into public.monthly_fees
 (id,team_id,athlete_id,billing_month,course_name,base_amount,discount_amount,payment_method)
values ('93000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000001',
 '82000000-0000-0000-0000-000000000001','2099-11-01','Fixture',12000,0,'bank');
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
do $$
declare
 t constant uuid:='00000000-0000-0000-0000-000000000001';
 f constant uuid:='93000000-0000-0000-0000-000000000001';
begin
 begin
  perform public.confirm_monthly_fees(t,array[f,f]);
  raise exception 'Old fee confirmation function still active';
 exception when sqlstate '22023' then null;
 end;
 if public.confirm_monthly_fees(t,array[f]) is distinct from 1 then
  raise exception 'Could not confirm the linked athlete fee';
 end if;
end $$;
reset role;
