begin;
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000002';
do $$
declare
 t uuid:='00000000-0000-0000-0000-000000000001';
 a uuid;
begin
 select id into strict a from public.athletes where user_id=auth.uid() and team_id=t;
 insert into public.athlete_schedule_entries(team_id,athlete_id,title,kind,start_date,end_date)
 values(t,a,'Private test','exam','2027-01-03','2027-01-05');
 begin
  insert into public.athlete_schedule_entries(team_id,athlete_id,title,kind,start_date,end_date)
  values(t,a,' PRIVATE TEST ','exam','2027-01-03','2027-01-05');
  raise exception 'Duplicate personal event was accepted';
 exception when unique_violation then null;
 end;
 begin
  insert into public.team_events(team_id,title,event_type,event_date,attendance_required) values(t,'Forbidden','other','2027-01-03',false);
  raise exception 'Athlete added a team event';
 exception when insufficient_privilege then null;
 end;
end $$;

set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000005';
do $$
begin
 if exists(select 1 from public.athlete_schedule_entries where title='Private test') then raise exception 'Unrelated member read a personal event'; end if;
end $$;

set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$
declare changed int;
begin
 if not exists(select 1 from public.athlete_schedule_entries where title='Private test') then raise exception 'Linked parent cannot read personal event'; end if;
 update public.athlete_schedule_entries set notes='Forbidden' where title='Private test';
 get diagnostics changed=row_count;
 if changed<>0 then raise exception 'Parent updated a personal event'; end if;
end $$;

set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
update public.athlete_schedule_entries set notes='Coach update' where title='Private test';
delete from public.athlete_schedule_entries where title='Private test';
do $$
begin
 begin
  insert into public.team_events(team_id,title,event_type,event_date,end_date,attendance_required,location,calendar_location_id)
  select team_id,title,event_type,event_date,end_date,attendance_required,location,calendar_location_id
  from public.team_events where title='3拠点のチーム大会';
  raise exception 'Duplicate team event was accepted';
 exception when unique_violation then null;
 end;
end $$;
update public.team_events set cancelled=true where title='3拠点のチーム大会';
reset role;

do $$
begin
 if exists(select 1 from public.athlete_schedule_entries where title='Private test') then raise exception 'Coach could not delete private event'; end if;
 if (select count(*) from public.notifications where title in ('個人予定が変更されました','個人予定が取り消されました') and user_id='10000000-0000-0000-0000-000000000003')<2
 then raise exception 'Linked parent did not receive change and cancellation notices'; end if;
 if exists(select 1 from public.notifications where title in ('個人予定が変更されました','個人予定が取り消されました') and user_id='10000000-0000-0000-0000-000000000005')
 then raise exception 'Personal event notice reached an unrelated account'; end if;
 if not exists(select 1 from public.notifications where title='予定の中止' and user_id='10000000-0000-0000-0000-000000000003')
 then raise exception 'Existing team cancellation notice did not run'; end if;
 if (select count(*) from public.event_attendance where status='undecided')<>5 then raise exception 'Calendar changes altered attendance'; end if;
end $$;
rollback;
