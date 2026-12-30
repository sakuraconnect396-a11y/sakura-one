-- Actual-shape subset and exact legacy trigger functions from read-only beta catalog.
alter table public.team_locations add column practice_days smallint;
create table public.practice_week_090(team_id uuid not null,athlete_id uuid not null,days int not null,primary key(team_id,athlete_id));
CREATE OR REPLACE FUNCTION private.prevent_duplicate_team_event_037()
 RETURNS trigger
 LANGUAGE plpgsql
 SET search_path TO ''
AS $function$
begin
 if new.cancelled then return new; end if;
 if tg_op='UPDATE' and not old.cancelled and
  row(old.team_id,old.event_type,old.calendar_closure,old.title,old.event_date,old.end_date,old.start_time,old.location,old.calendar_location_id)
  is not distinct from
  row(new.team_id,new.event_type,new.calendar_closure,new.title,new.event_date,new.end_date,new.start_time,new.location,new.calendar_location_id)
 then return new; end if;
 perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(new.team_id::text,37));
 if exists(select 1 from public.team_events e where e.team_id=new.team_id and e.id<>new.id and not e.cancelled
  and e.event_type=new.event_type and e.calendar_closure=new.calendar_closure
  and lower(btrim(e.title))=lower(btrim(new.title)) and e.event_date=new.event_date
  and coalesce(e.end_date,e.event_date)=coalesce(new.end_date,new.event_date)
  and e.start_time is not distinct from new.start_time
  and (case when new.calendar_location_id is null or e.calendar_location_id is null
    then lower(btrim(coalesce(e.location,'')))=lower(btrim(coalesce(new.location,'')))
    else e.calendar_location_id=new.calendar_location_id end)
 ) then raise exception 'Duplicate team event' using errcode='23505'; end if;
 return new;
end $function$;

CREATE OR REPLACE FUNCTION public.notify_team_event()
 RETURNS trigger
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
BEGIN
  INSERT INTO public.notifications (
    team_id, user_id, notification_type,
    title, body, reference_id
  )
  SELECT DISTINCT
    NEW.team_id,
    m.user_id,
    'event',
    CASE
      WHEN NEW.cancelled THEN '予定の中止'
      WHEN TG_OP = 'INSERT' THEN '新しい予定'
      ELSE '予定の変更'
    END,
    'スケジュールをご確認ください。',
    NEW.id
  FROM public.team_members m
  WHERE m.team_id = NEW.team_id
  AND m.user_id IS DISTINCT FROM auth.uid();

  RETURN NEW;
END;
$function$;

CREATE OR REPLACE FUNCTION public.practice_roster_v1()
 RETURNS trigger
 LANGUAGE plpgsql
 SET search_path TO ''
AS $function$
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
end $function$;

CREATE OR REPLACE FUNCTION public.register_event_athletes(p_team_id uuid, p_event_id uuid, p_athlete_ids uuid[] DEFAULT NULL::uuid[])
 RETURNS integer
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  inserted_count integer;
BEGIN
  IF auth.uid() IS NULL
    OR NOT public.is_team_coach(p_team_id)
  THEN
    RAISE EXCEPTION 'Access denied';
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM public.team_events e
    WHERE e.team_id = p_team_id
    AND e.id = p_event_id
    AND e.cancelled = false
    AND e.attendance_required = true
  ) THEN
    RAISE EXCEPTION 'Invalid event';
  END IF;

  INSERT INTO public.event_attendance (
    team_id, event_id, athlete_id,
    status, updated_by
  )
  SELECT
    p_team_id,
    p_event_id,
    a.id,
    'attending',
    auth.uid()
  FROM public.athletes a
  WHERE a.team_id = p_team_id
    AND a.status = 'active'
    AND (
      p_athlete_ids IS NULL
      OR a.id = ANY(p_athlete_ids)
    )
  ON CONFLICT DO NOTHING;

  GET DIAGNOSTICS inserted_count = ROW_COUNT;

  RETURN inserted_count;
END;
$function$;

revoke all on function private.prevent_duplicate_team_event_037(),public.notify_team_event(),public.practice_roster_v1(),public.register_event_athletes(uuid,uuid,uuid[]) from public,anon,authenticated,service_role;
grant execute on function public.notify_team_event(),public.practice_roster_v1(),public.register_event_athletes(uuid,uuid,uuid[]) to service_role;
grant execute on function public.register_event_athletes(uuid,uuid,uuid[]) to authenticated;
create trigger prevent_duplicate_team_event_037 before insert or update on public.team_events for each row execute function private.prevent_duplicate_team_event_037();
create trigger notify_team_event_change after insert or update on public.team_events for each row execute function public.notify_team_event();
create trigger practice_roster_v1 after insert or update of event_type,calendar_location_id,attendance_required on public.team_events for each row execute function public.practice_roster_v1();
