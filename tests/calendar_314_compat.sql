-- Two households, one unrelated team. No transports or production rows.
insert into auth.users select uid314(i) from generate_series(2,6)i;
insert into auth.sessions values(uid314(11),uid314(11),null),(uid314(12),uid314(12),null);
insert into team_members values(uid314(1),uid314(11),'parent'),(uid314(13),uid314(12),'coach');
insert into parent_links values(uid314(1),uid314(8),uid314(11));
insert into training_team_settings values(uid314(1),'middle_school');
insert into team_locations values(uid314(1),uid314(20),true,127);
insert into athlete_locations select uid314(1),uid314(i),uid314(20) from generate_series(7,8)i;
insert into practice_week_090 values(uid314(1),uid314(7),1<<extract(dow from current_date+3)::int),
 (uid314(1),uid314(8),127);
select login314(2);
insert into team_events(team_id,id,event_type,event_date,calendar_location_id,cancelled,attendance_required,title)
 select uid314(1),uid314(i),'practice',current_date+i-18,uid314(20),false,true,'通常' from generate_series(21,22)i;
-- Save actual rows and coach exclusions for the JS headcount calculation.
create function public.snapshot314() returns jsonb language sql as $$
 select jsonb_build_object('events',(select jsonb_agg(e) from team_events e where not e.joint_v1),
 'rows',(select jsonb_agg(a) from event_attendance a where event_id in (uid314(21),uid314(22))),
 'off',coach_practice_exclusions_118(uid314(1),current_date))
$$;
create temp table snapshots314(step int, data jsonb);
insert into snapshots314 values(1,snapshot314());
set role authenticated;
select login314(4);
update event_attendance set status='absent',reason='欠席' where athlete_id=uid314(7) and event_id=uid314(21);
select submit_makeup_request(uid314(1),uid314(7),uid314(21),uid314(22)) as request_id \gset
select login314(2);
reset role;
insert into snapshots314 values(2,snapshot314());
set role authenticated;
select decide_makeup_request(uid314(1),:'request_id',true);
reset role;
insert into snapshots314 values(3,snapshot314());
do $$begin
 assert (select count(*)=4 from event_attendance);
 assert (select count(*)=1 from private.attendance_history_v1);
 assert (select count(*)=2 from notifications where reference_id=uid314(21) and notification_type='attendance');
 assert (select count(*)=5 from notifications where reference_id=uid314(21) and notification_type='event');
end$$;
\copy (select data from snapshots314 order by step) to stdout
set role authenticated;
do $$begin
 perform create_joint_v1(uid314(1),array[uid314(7)],array[current_date+5],'{"title":"合同練習","start_time":"12:00","end_time":"13:00"}');
end$$;
reset role;
update event_attendance set reason='非公開' where event_id in (select id from team_events where joint_v1);
do $$begin
 assert not exists(select from notifications where reference_id in (select id from team_events where joint_v1));
 assert exists(select from read_attendance_history_v1(uid314(1),(select id from team_events where joint_v1),uid314(7)));
end$$;
set role authenticated;
do $$declare e uuid;i int;begin
 select id into strict e from team_events where joint_v1;
 foreach i in array array[6,11,12] loop
  perform login314(i);
  assert not exists(select from team_events where id=e);
  assert not exists(select from event_attendance where event_id=e);
  assert not private.trip_event_available_049(uid314(1),e,true);
  assert coach_practice_exclusions_118(uid314(1),current_date)='[]'::jsonb;
  begin perform read_attendance_history_v1(uid314(1),e,uid314(7));raise exception 'history leak';
  exception when insufficient_privilege then null;end;
  begin perform team_annual_report_046(uid314(1),2026);raise exception 'annual leak';
  exception when insufficient_privilege then null;end;
  begin perform school_activity_report_047(uid314(1),2026);raise exception 'school leak';
  exception when insufficient_privilege then null;end;
 end loop;
end$$;
reset role;
-- Model previously created inbox rows and a late delivery attempt after each edit.
create function public.check_removed314(e uuid,users314 int[]) returns void language plpgsql as $$
declare i int;begin
 foreach i in array users314 loop
  begin
   insert into notifications(team_id,user_id,reference_id,notification_type)
    values(uid314(1),uid314(i),e,'event');
   raise exception 'late notice accepted';
  exception when insufficient_privilege then null;end;
  perform login314(i);
  set local role authenticated;
  assert not exists(select from notifications where reference_id=e);
  assert not exists(select from team_events where id=e);
  assert not exists(select from event_attendance where event_id=e);
  reset role;
 end loop;
end$$;
do $$declare e uuid;begin
 select id into strict e from team_events where joint_v1;
 insert into notifications(team_id,user_id,reference_id,notification_type)
 select uid314(1),uid314(i),e,'event' from unnest(array[3,4]) i;
 perform login314(2);
 set local role authenticated;
 perform change_joint_v1(uid314(1),e,array[uid314(7)],array[uid314(8)],false);
 assert (select count(*)=1 from event_attendance where event_id=e);
 reset role;
 perform check_removed314(e,array[3,4]);
 insert into notifications(team_id,user_id,reference_id,notification_type)
 select uid314(1),uid314(i),e,'event' from unnest(array[6,11]) i;
 perform login314(11);
 set local role authenticated;
 assert exists(select from notifications where reference_id=e);
 perform login314(2);
 perform change_joint_v1(uid314(1),e,array[uid314(8)],array[]::uuid[],true);
 reset role;
 perform check_removed314(e,array[3,4,6,11]);
 assert (select count(*)=4 from notifications where reference_id=e);
 assert (select count(*)=2 from event_attendance where event_id=e);
end$$;
