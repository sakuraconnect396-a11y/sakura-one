-- The generic team fan-out runs before the joint roster exists.
-- Keep the original function and event timing for ordinary schedules.
create or replace trigger notify_team_event_change after insert or update on public.team_events
 for each row when (not new.joint_v1) execute function public.notify_team_event();
create function sakura_private.ordinary_event314(t uuid,e uuid) returns boolean
 language sql stable security invoker set search_path='' as $$
 select exists(select from public.team_events where team_id=t and id=e and not joint_v1)
$$;
revoke all on function sakura_private.ordinary_event314(uuid,uuid) from public,anon;
grant execute on function sakura_private.ordinary_event314(uuid,uuid) to authenticated;
create or replace trigger notify_attendance_update after update on public.event_attendance
 for each row when (sakura_private.ordinary_event314(new.team_id,new.event_id)
 and (new.related_event_id is null or sakura_private.ordinary_event314(new.team_id,new.related_event_id))
 and sakura_private.ordinary_event314(old.team_id,old.event_id)
 and (old.related_event_id is null or sakura_private.ordinary_event314(old.team_id,old.related_event_id)))
 execute function public.notify_attendance_change();
-- Inside the isolated migration transaction, after 269 and 270.
create policy joint_delete314 on public.team_events as restrictive for delete
 using (not joint_v1);
create policy joint_related314 on public.event_attendance as restrictive for all
 using (related_event_id is null or sakura_private.joint_access269(team_id,related_event_id,athlete_id))
 with check (related_event_id is null or sakura_private.joint_access269(team_id,related_event_id,athlete_id));
-- Previously delivered inbox rows must follow membership changes too.
create policy joint_inbox314 on public.notifications as restrictive for select
 using (reference_id is null or sakura_private.joint_access269(team_id,reference_id,null));
create policy joint_guest314 on public.team_events as restrictive for all to anon
 using (not joint_v1) with check (not joint_v1);
-- Verify client grants on the new RPCs.
do $$
declare f regprocedure;
begin
 for f in select oid::regprocedure from pg_proc where pronamespace='public'::regnamespace
 and proname in ('coach_lesson_booking_write_v2','coach_lesson_booking_read_one_v2',
 'coach_lesson_bookings_read_v2','create_joint_v1','change_joint_v1','joint_ids_v1')
 loop
  if has_function_privilege('anon',f,'execute') or not has_function_privilege('authenticated',f,'execute')
  then raise exception 'unexpected RPC grants %',f; end if;
 end loop;
end$$;
