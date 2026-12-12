begin;
insert into public.team_events(id,team_id,title,event_type,event_date)
values('49000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000001','Fixture trip','camp','2075-04-01');
insert into public.event_attendance(team_id,event_id,athlete_id)
values('00000000-0000-0000-0000-000000000001','49000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001');
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
insert into public.trip_plans_049(team_id,event_id,meeting_place)
values('00000000-0000-0000-0000-000000000001','49000000-0000-0000-0000-000000000001','Fixture meeting place');
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$ begin
 if exists(select 1 from public.trip_plans_049) then raise exception 'Parent saw trip draft';end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
update public.trip_plans_049 set published=true;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$ begin
 if (select count(*) from public.trip_plans_049)<>1 then raise exception 'Participant guardian could not see published trip';end if;
 update public.trip_plans_049 set meeting_place='Forbidden';
 if found then raise exception 'Guardian edited the plan';end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000005';
do $$ begin
 if exists(select 1 from public.trip_plans_049) then raise exception 'Other team saw trip';end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
update public.team_events set cancelled=true where id='49000000-0000-0000-0000-000000000001';
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$ begin
 if exists(select 1 from public.trip_plans_049) then raise exception 'Cancelled trip visible to participants';end if;
end $$;
rollback;
