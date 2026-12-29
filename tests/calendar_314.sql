create function public.uid314(i int) returns uuid language sql immutable as $$select lpad(i::text,32,'0')::uuid$$;
insert into teams values(uid314(1));
insert into auth.sessions select uid314(i),uid314(i),null from generate_series(2,6)i;
insert into team_members select uid314(1),uid314(i),r from (values(2,'coach'),(3,'athlete'),(4,'parent'),(5,'coach'),(6,'athlete')) x(i,r);
insert into athletes values(uid314(1),uid314(7),uid314(3),'active'),(uid314(1),uid314(8),uid314(6),'active');
insert into parent_links values(uid314(1),uid314(7),uid314(4));
create function public.login314(i int) returns void language plpgsql as $$
begin
 perform set_config('request.jwt.claim.sub',uid314(i)::text,false);
 perform set_config('request.jwt.claims',json_build_object('session_id',uid314(i))::text,false);
end$$;
set role authenticated;
do $$begin
 perform login314(2);
 perform create_joint_v1(uid314(1),array[uid314(7)],array[current_date+3],'{"title":"合同練習","start_time":"12:00","end_time":"13:00"}');
 perform coach_lesson_booking_write_v2(uid314(1),uid314(9),'create_confirmed',
 p_options=>jsonb_build_array(jsonb_build_object('start',(current_date+3)::text||'T03:00:00Z','end',(current_date+3)::text||'T04:00:00Z')),p_title=>'面談');
 assert coach_lesson_booking_read_one_v2(uid314(1),uid314(9)) is not null;
 perform login314(5);
 assert coach_lesson_booking_read_one_v2(uid314(1),uid314(9)) is null;
end$$;
reset role;
insert into notifications(team_id,user_id,reference_id) select team_id,uid314(4),id from team_events;
set role authenticated;
do $$begin
 for i in 3..4 loop
  perform login314(i);
  assert (select count(*)=1 from team_events);
  assert (select count(*)=1 from event_attendance);
  begin
   perform coach_lesson_booking_read_one_v2(uid314(1),uid314(9));
   raise exception 'memo accessible';
  exception when insufficient_privilege then null;end;
 end loop;
 assert exists(select from notifications);
 perform login314(6);
 assert not exists(select from team_events);
 assert not exists(select from event_attendance);
end$$;
reset role;
delete from parent_links where parent_user_id=uid314(4);
set role authenticated;
do $$begin
 perform login314(4);
 assert not exists(select from notifications);
 assert not exists(select from team_events);
end$$;
reset role;
\ir ../drafts/calendar_314_freeze.sql
set role authenticated;
do $$begin
 perform login314(2);
 assert not exists(select from team_events);
 assert not exists(select from event_attendance);
 assert not has_function_privilege(current_user,'coach_lesson_booking_read_one_v2(uuid,uuid)','execute');
end$$;
reset role;
do $$begin
 assert exists(select from private.coach_lesson_bookings_v2);
 assert exists(select from team_events);
 assert exists(select from event_attendance);
end$$;
\echo calendar containment OK
update event_attendance set updated_at=now() where event_id in (select id from team_events where joint_v1);
do $$begin assert not exists(select from local_delivery314); end$$;
insert into team_events(team_id,id,event_type,title,event_date) values(uid314(1),uid314(10),'race','大会',current_date);
insert into event_attendance(team_id,event_id,athlete_id,status) values(uid314(1),uid314(10),uid314(8),'pending');
update event_attendance set updated_at=now() where event_id=uid314(10);
do $$begin assert (select count(distinct kind)=2 from local_delivery314); end$$;
\echo ordinary notification paths preserved
