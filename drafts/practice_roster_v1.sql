-- Capture the class once, in the transaction that creates the practice.
-- Keep the caller's RLS and use the existing coach-only registration RPC.
create function public.practice_roster_v1() returns trigger
language plpgsql security invoker set search_path = '' as $$
declare ids uuid[];
begin
  if tg_op='UPDATE' then
    if (old.event_type='practice' or new.event_type='practice')
       and (old.event_type,old.calendar_location_id) is distinct from (new.event_type,new.calendar_location_id)
       and exists(select from public.event_attendance where team_id=old.team_id and event_id=old.id)
    then raise exception 'Cannot move an assigned practice between classes'; end if;
    if (old.event_type,old.calendar_location_id,old.attendance_required)
       is not distinct from (new.event_type,new.calendar_location_id,new.attendance_required)
    then return new; end if;
  end if;
  if new.event_type='practice' and new.attendance_required and not new.cancelled then
    if not exists(select from public.team_locations where team_id=new.team_id and id=new.calendar_location_id and is_active)
    then raise exception 'An active practice location is required'; end if;
    select coalesce(array_agg(athlete_id),array[]::uuid[]) into ids
    from public.athlete_locations where team_id=new.team_id and location_id=new.calendar_location_id;
    perform public.register_event_athletes(new.team_id,new.id,ids);
  end if;
  return new;
end $$;
revoke execute on function public.practice_roster_v1() from public,anon,authenticated;
create trigger practice_roster_v1 after insert or update of event_type, calendar_location_id, attendance_required
on public.team_events for each row execute function public.practice_roster_v1();

-- The makeup RPC inserts attendance before it marks the request approved.
-- Check at commit so that the completed decision is visible.
create function sakura_private.check_practice_class_v1() returns trigger
language plpgsql security definer set search_path = '' as $$
declare site uuid;
begin
  select calendar_location_id into site from public.team_events
    where team_id=new.team_id and id=new.event_id and event_type='practice';
  if site is not null
    and not exists(select from public.athlete_locations
      where team_id=new.team_id and location_id=site and athlete_id=new.athlete_id)
    and not exists(select from public.makeup_requests
      where team_id=new.team_id and target_event_id=new.event_id
        and athlete_id=new.athlete_id and status='approved')
  then raise exception 'Practice class mismatch'; end if;
  return null;
end $$;
revoke execute on function sakura_private.check_practice_class_v1() from public,anon,authenticated;
create constraint trigger check_practice_class_v1 after insert on public.event_attendance
deferrable initially deferred for each row execute function sakura_private.check_practice_class_v1();
