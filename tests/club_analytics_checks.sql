begin;
update private.club_membership_clock_043 set started_at=now()-interval '40 days';
update private.club_membership_history_043 set recorded_at=now()-interval '40 days';
insert into public.club_trial_applications_042(team_id,contact_name,email,source)
values ('00000000-0000-0000-0000-000000000001','Fixture contact','fixture@example.invalid','search');
update public.athletes set status='withdrawn'
where team_id='00000000-0000-0000-0000-000000000001' and id='20000000-0000-0000-0000-000000000001';
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
do $$
declare report jsonb;
begin
 report:=public.club_analytics_043('00000000-0000-0000-0000-000000000001');
 if report#>>'{sources,0,source}' is distinct from 'search'
 or report#>>'{sources,0,applied}' is distinct from '1'
 or report#>>'{cohort,withdrawn}' is distinct from '1'
 or report->'monthly_fee_estimate' is distinct from 'null'::jsonb
 or report::text like '%example.invalid%' then raise exception 'Incorrect analytics: %',report;end if;
end $$;
reset role;
insert into public.organization_modules_041(team_id,club_finance) values('00000000-0000-0000-0000-000000000001',true);
insert into public.monthly_fees(team_id,athlete_id,billing_month,course_name,base_amount,payment_method,payment_status)
select '00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001',
 (date_trunc('month',now() at time zone 'Asia/Tokyo')-month_ago*interval '1 month')::date,
 'フリー',1000*month_ago,'cash','unpaid' from generate_series(1,3) as month_ago;
set local role authenticated;
do $$ begin
 if (public.club_analytics_043('00000000-0000-0000-0000-000000000001')->>'monthly_fee_estimate')::numeric is distinct from 2000::numeric
 then raise exception 'Incorrect fee estimate'; end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$ begin
 perform public.club_analytics_043('00000000-0000-0000-0000-000000000001');
 raise exception 'Parent accessed club analytics';
exception when insufficient_privilege then null;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000005';
do $$ begin
 perform public.club_analytics_043('00000000-0000-0000-0000-000000000001');
 raise exception 'Other team accessed club analytics';
exception when insufficient_privilege then null;
end $$;
rollback;
