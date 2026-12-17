-- Validate the archived table, trigger and coach read after isolated restore.
begin;
-- Existing triggers must work without exposing the trigger function as an RPC.
do $$ begin
 if has_function_privilege('anon','public.update_attendance_time()','EXECUTE')
 or has_function_privilege('authenticated','public.update_attendance_time()','EXECUTE')
 then raise exception 'Unexpected direct attendance trigger privilege'; end if;
end $$;
create function pg_temp.fixture_attendance_history() returns jsonb language sql as $$
 select coalesce(jsonb_agg(to_jsonb(h)),'[]'::jsonb)
 from public.read_attendance_history_v1(
  '00000000-0000-0000-0000-000000000001','70000000-0000-0000-0000-000000000002',
  '20000000-0000-0000-0000-000000000001',null) h
$$;
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
update public.event_attendance set status='absent',reason='架空の体調不良'
 where team_id='00000000-0000-0000-0000-000000000001'
   and event_id='70000000-0000-0000-0000-000000000002'
   and athlete_id='20000000-0000-0000-0000-000000000001';
do $$ begin
 if not exists (
  select 1 from public.event_attendance
  where team_id='00000000-0000-0000-0000-000000000001'
    and event_id='70000000-0000-0000-0000-000000000002'
    and athlete_id='20000000-0000-0000-0000-000000000001'
    and updated_by=auth.uid() and updated_at=now() and status='absent'
 ) then raise exception 'Attendance actor or timestamp missing'; end if;
 begin
  perform pg_temp.fixture_attendance_history();
  raise exception 'Linked guardian read coach attendance history';
 exception when insufficient_privilege then null;
 end;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
do $$ declare response jsonb:=pg_temp.fixture_attendance_history(); begin
 if jsonb_array_length(response)<>1
 or response->0->>'actor_role' is distinct from 'parent'
 or response->0->>'status' is distinct from 'absent'
 or response->0->>'reason' is distinct from '架空の体調不良'
 then raise exception 'Attendance history missing after recovery: %',response; end if;
end $$;
rollback;

do $$ begin
 if not exists (
  select 1 from public.event_attendance
  where team_id='00000000-0000-0000-0000-000000000001'
    and event_id='70000000-0000-0000-0000-000000000002'
    and athlete_id='20000000-0000-0000-0000-000000000001'
    and status='attending' and updated_by is null
 ) then raise exception 'Attendance fixture rollback failed'; end if;
end $$;
