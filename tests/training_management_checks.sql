begin;
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
insert into public.wellness_staff(team_id,athlete_id,user_id)
select team_id,id,'10000000-0000-0000-0000-000000000006' from public.athletes where name='Synthetic A';
do $$
begin
 if exists(select 1 from public.wellness_entries) then raise exception 'Unassigned coach saw a health entry'; end if;
 begin
  insert into public.wellness_staff(team_id,athlete_id,user_id)
  select team_id,id,'10000000-0000-0000-0000-000000000003' from public.athletes where name='Synthetic A';
  raise exception 'Guardian became staff';
 exception when insufficient_privilege then null;
 end;
end $$;

set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000002';
do $$
declare a record;
begin
 select * into strict a from public.athletes where user_id=auth.uid();
 perform public.save_morning_check_039(a.team_id,a.id,'2026-12-10','{"condition":3,"sleep_hours":7.5,"hrv":0}',
 '{"condition":"guardian","sleep_hours":"private","hrv":"staff"}');
 perform public.save_morning_check_039(a.team_id,a.id,'2026-12-10','{"condition":4}','{}');
 if (select count(*) from public.wellness_entries where recorded_on='2026-12-10')<>3 then raise exception 'Check-in duplicated fields'; end if;
 begin
  perform public.save_morning_check_039(a.team_id,a.id,'2026-12-10','{"weight":45}','{"weight":"private"}');
  raise exception 'Weight was accepted for a minor';
 exception when insufficient_privilege then null;
 end;
 begin
  perform public.save_morning_check_039(a.team_id,a.id,'2026-12-10','{"condition":1.5}','{}');
  raise exception 'Fractional face rating was accepted';
 exception when check_violation then null;
 end;
end $$;

set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$ begin
 if (select count(*) from public.wellness_entries where recorded_on='2026-12-10' and field='condition' and numeric_value=4)<>1
 or exists(select 1 from public.wellness_entries where field in ('sleep_hours','hrv','weight'))
 then raise exception 'Guardian access did not respect field consent'; end if;
end $$;

set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000006';
do $$ begin
 if (select count(*) from public.my_wellness_assignments_039())<>1 or (select count(*) from public.wellness_entries where field='hrv' and numeric_value=0)<>1
 or exists(select 1 from public.wellness_entries where field in ('condition','sleep_hours','weight')) then raise exception 'Staff access escaped assigned consent'; end if;
end $$;

set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000005';
do $$ begin
 if exists(select 1 from public.my_wellness_assignments_039()) or exists(select 1 from public.wellness_entries) then raise exception 'Unrelated role read wellness information'; end if;
end $$;

set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000002';
update public.wellness_preferences set scope='private' where field='hrv';
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000006';
do $$ begin
 if exists(select 1 from public.wellness_entries) or exists(select 1 from public.my_wellness_assignments_039()) then raise exception 'Revoked consent did not take effect'; end if;
end $$;
rollback;
