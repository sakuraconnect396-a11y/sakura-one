begin;
insert into public.organization_modules_041(team_id,club_finance) values('00000000-0000-0000-0000-000000000001',true);
insert into public.team_locations(id,team_id,name) values
 ('73000000-0000-0000-0000-000000000011','00000000-0000-0000-0000-000000000001','Fixture West'),
 ('73000000-0000-0000-0000-000000000012','00000000-0000-0000-0000-000000000001','Fixture East'),
 ('73000000-0000-0000-0000-000000000013','00000000-0000-0000-0000-000000000002','Other team site');
insert into public.athlete_locations(team_id,athlete_id,location_id)
select '00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001',id from public.team_locations
where id in ('73000000-0000-0000-0000-000000000011','73000000-0000-0000-0000-000000000012');
insert into public.monthly_fees(team_id,athlete_id,billing_month,course_name,base_amount,payment_method,payment_status,paid_at)
values
 ('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','2025-03-01','フリー',5000,'cash','paid','2025-03-31 15:00Z'),
 ('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','2025-04-01','フリー',6000,'cash','paid','2025-05-01 00:00Z'),
 ('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','2025-05-01','フリー',7000,'cash','unpaid',null);

set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
do $$
declare t uuid:='00000000-0000-0000-0000-000000000001'; row_total record;
begin
 insert into public.club_expense_rules_041(team_id,title,amount,from_month,to_month,location_id)
 values(t,'Fixture rent',1000,'2025-04-01','2025-05-01','73000000-0000-0000-0000-000000000011');
 if public.register_club_fixed_expenses_041(t,2025)<>2 or public.register_club_fixed_expenses_041(t,2025)<>0
 then raise exception 'Recurring expenses were double counted';end if;
 insert into public.club_cash_entries_041(team_id,kind,title,amount,occurred_on)
 values(t,'income','Fixture event income',900,'2025-04-15');
 select sum(billed) billed,sum(settled) settled,sum(pending) pending,sum(cash_fees) cash_fees,sum(expense) expense,sum(other_income) other_income
 into row_total from public.club_finance_rows_041(t,2025);
 if row_total is distinct from row(13000::numeric,6000::numeric,7000::numeric,11000::numeric,2000::numeric,900::numeric)
 then raise exception 'Incorrect or duplicated annual totals: %',row_total;end if;
 if (select sum(expense) from public.club_finance_rows_041(t,2025) where site='Fixture West')<>2000
 then raise exception 'Site subtotal incorrect';end if;
 begin
  insert into public.club_cash_entries_041(team_id,kind,title,amount,occurred_on,location_id)
  values(t,'income','Forbidden',900,'2025-04-15','73000000-0000-0000-0000-000000000013');
  raise exception 'Cross-team site was used';
 exception when foreign_key_violation then null;
 end;
end $$;

set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$
begin
 if exists(select 1 from public.club_cash_entries_041) then raise exception 'Guardian saw finance entries';end if;
 begin
  perform public.club_finance_rows_041('00000000-0000-0000-0000-000000000001',2025);
  raise exception 'Guardian read finance report';
 exception when insufficient_privilege then null;
 end;
end $$;

set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000005';
do $$ begin
 if exists(select 1 from public.club_cash_entries_041) then raise exception 'Other team saw entries';end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
insert into public.training_team_settings(team_id,team_kind)
values('00000000-0000-0000-0000-000000000001','company');
do $$ begin
 if exists(select 1 from public.club_cash_entries_041) then raise exception 'Company inherited club finance';end if;
end $$;
update public.training_team_settings set team_kind='club';
do $$ begin
 if (select count(*) from public.club_cash_entries_041)<>3 then raise exception 'Changing team type lost records';end if;
end $$;
set local role anon;
do $$ begin
 if has_function_privilege(current_user,'public.club_finance_rows_041(uuid,int)','EXECUTE')
 then raise exception 'Anonymous account can reach finance report';end if;
end $$;
rollback;
