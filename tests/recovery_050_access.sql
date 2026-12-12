begin;
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
do $$ begin
 if not exists(select 1 from public.club_trial_applications_042 where email='recovery@example.invalid')
 or not exists(select 1 from public.staff_operations_045 where compensation_yen=2000)
 or not exists(select 1 from public.club_inventory_044 where stock=4)
 or (select sum(other_income) from public.club_finance_rows_041('00000000-0000-0000-0000-000000000001',2026)) is distinct from 3000::numeric
 then raise exception 'Recovered organization data unavailable to coach';end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$ begin
 if exists(select 1 from public.club_trial_applications_042) or exists(select 1 from public.staff_operations_045)
 or exists(select 1 from public.club_inventory_044)
 or (select count(*) from public.trip_plans_049 where meeting_place='Synthetic meeting place')<>1
 then raise exception 'Recovered guardian permissions changed';end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000005';
do $$ begin
 if exists(select 1 from public.trip_plans_049) or exists(select 1 from public.club_trial_applications_042)
 or exists(select 1 from public.club_cash_entries_041) then raise exception 'Recovered cross-team scope changed';end if;
end $$;
set local role anon;
do $$ begin
 if has_table_privilege(current_user,'public.trip_plans_049','SELECT') or
 has_table_privilege(current_user,'public.club_trial_applications_042','SELECT')
 then raise exception 'Recovered anonymous access widened';end if;
end $$;
rollback;
