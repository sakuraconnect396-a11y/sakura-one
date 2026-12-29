-- Synthetic PG17 fixture only. Function bodies from the read-only beta catalog.
-- No users, configuration values or external calls. Retain the local t parameter alias for the coach helper.
create or replace function sakura_private.check_makeup_events(p_team uuid, p_athlete uuid, p_source uuid, p_target uuid) returns void
language plpgsql  security invoker set search_path='' as $$
begin
 if not exists(
  select 1 from public.team_events e where e.team_id=p_team and e.id=p_source
  and e.event_type='practice' and not e.cancelled and e.attendance_required
 ) then raise exception 'Absence required'; end if;
 if not exists(select 1 from public.team_events e where e.team_id=p_team and e.id=p_target and e.event_type in ('practice','makeup') and not e.cancelled and e.attendance_required and e.event_date >= (now() at time zone 'Asia/Tokyo')::date) then raise exception 'Invalid target'; end if;
 if exists(select 1 from public.event_attendance a where a.team_id=p_team and a.event_id=p_target and a.athlete_id=p_athlete) and not sakura_private.off_day_roster_111(p_team,p_athlete,p_target) then raise exception 'Already assigned to target'; end if;
end $$;
revoke all on function sakura_private.check_makeup_events from public,anon,authenticated;

create or replace function sakura_private.decide_makeup(p_team uuid, p_request uuid, p_approve boolean) returns text
language plpgsql  security definer set search_path='' as $$
declare r public.makeup_requests%rowtype; result_status text;
begin
 if auth.uid() is null or not coalesce(public.is_team_coach(p_team),false) then raise exception 'Access denied'; end if;
 if p_approve is null then raise exception 'Decision required'; end if;
 select * into r from public.makeup_requests where team_id=p_team and id=p_request for update;
 if not found or r.status<>'pending' then raise exception 'No pending request'; end if;
 if p_approve then
  perform 1 from public.athletes where team_id=p_team and id=r.athlete_id and status='active' for update;
  if not found then raise exception 'Inactive athlete'; end if;
  perform 1 from public.team_events where team_id=p_team and id=r.source_event_id and event_type='practice' and not cancelled and attendance_required for update;
  if not found then raise exception 'Invalid source'; end if;
  perform 1 from public.team_events where team_id=p_team and id=r.target_event_id and event_type in ('practice','makeup') and not cancelled and attendance_required and event_date >= (now() at time zone 'Asia/Tokyo')::date for update;
  if not found then raise exception 'Invalid target'; end if;
  perform 1 from public.event_attendance where team_id=p_team and event_id=r.source_event_id and athlete_id=r.athlete_id and status='absent' for update;
  if not found then raise exception 'Absence required'; end if;
  insert into public.event_attendance(team_id,event_id,athlete_id,status,updated_by)
  values(p_team,r.target_event_id,r.athlete_id,'attending',auth.uid())
  on conflict do nothing;
  if not found then
   perform 1 from public.event_attendance where team_id=p_team and athlete_id=r.athlete_id and event_id=r.target_event_id for update;
   if not sakura_private.off_day_roster_111(p_team,r.athlete_id,r.target_event_id) then raise exception 'Already assigned to target'; end if;
  end if;

  result_status:='approved';
 else
  result_status:='rejected';
 end if;
 update public.makeup_requests set status=result_status,decided_by=auth.uid(),decided_at=now() where id=r.id and team_id=p_team;
 insert into public.notifications(team_id,user_id,notification_type,title,body,reference_id)
 select distinct p_team,m.user_id,'attendance',case when p_approve then '振替申請が承認されました' else '振替申請が否認されました' end,'振替申請の結果をご確認ください。',r.id
 from public.team_members m join public.athletes a on a.team_id=m.team_id and a.id=r.athlete_id
 where m.team_id=p_team and (m.user_id=a.user_id or exists(select 1 from public.parent_links l where l.team_id=p_team and l.athlete_id=r.athlete_id and l.parent_user_id=m.user_id));
 -- Earlier checks can predate a lock wait. Reject the whole transaction,
 -- including attendance and notification writes, if access was withdrawn.
 if not coalesce(public.is_team_coach(p_team),false) then
  raise exception 'Access denied';
 end if;
 return result_status;
end $$;
revoke all on function sakura_private.decide_makeup from public,anon,authenticated;
grant execute on function sakura_private.decide_makeup to authenticated;
create or replace function public.is_team_coach(t uuid) returns boolean
language sql stable security definer set search_path='' as $$
  SELECT EXISTS (
    SELECT 1 FROM public.team_members
    WHERE team_id = t
    AND user_id = auth.uid()
    AND role = 'coach'
  );
$$;
revoke all on function public.is_team_coach from public,anon,authenticated;
grant execute on function public.is_team_coach to authenticated;
create or replace function public.notify_attendance_change() returns trigger
language plpgsql  security definer set search_path='' as $$
BEGIN
  IF OLD.status IS DISTINCT FROM NEW.status
    OR OLD.reason IS DISTINCT FROM NEW.reason
  THEN
    INSERT INTO public.notifications (
      team_id, user_id, notification_type,
      title, body, reference_id
    )
    SELECT DISTINCT
      NEW.team_id,
      m.user_id,
      'attendance',
      CASE
        WHEN NEW.status = 'absent'
          THEN '不参加の連絡'
        WHEN NEW.status = 'attending'
          THEN '参加への変更'
        ELSE '出欠情報の変更'
      END,
      '選手の出欠情報をご確認ください。',
      NEW.event_id
    FROM public.team_members m
    WHERE m.team_id = NEW.team_id
    AND m.role = 'coach'
    AND m.user_id IS DISTINCT FROM auth.uid();
  END IF;

  RETURN NEW;
END;
$$;
revoke all on function public.notify_attendance_change from public,anon,authenticated;

create or replace function public.notify_team_event() returns trigger
language plpgsql  security definer set search_path='' as $$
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
$$;
revoke all on function public.notify_team_event from public,anon,authenticated;

create or replace function public.register_event_athletes(p_team_id uuid, p_event_id uuid, p_athlete_ids uuid[] DEFAULT NULL::uuid[]) returns integer
language plpgsql  security definer set search_path='' as $$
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
$$;
revoke all on function public.register_event_athletes from public,anon,authenticated;
grant execute on function public.register_event_athletes to authenticated;
create or replace function public.coach_practice_exclusions_118(t uuid, first_day date) returns jsonb
language sql stable security definer set search_path='' as $$
 select coalesce(jsonb_agg(jsonb_build_array(e.id,a.athlete_id,first_day+n)), '[]'::jsonb)
 from public.team_events e
 join public.event_attendance a on a.team_id=e.team_id and a.event_id=e.id
 join public.practice_week_090 w on w.team_id=a.team_id and w.athlete_id=a.athlete_id
 join generate_series(0,30) as days_in_view(n)
   on first_day+n between e.event_date and coalesce(e.end_date,e.event_date)
 where e.team_id=t and (select public.is_team_coach(t))
 and e.event_type='practice' and not e.cancelled and e.attendance_required
 and e.event_date<=first_day+30 and coalesce(e.end_date,e.event_date)>=first_day
 and a.status='attending'
 and (w.days & (1 << extract(dow from first_day+n)::int))=0
 and not exists(select from public.makeup_requests m where m.team_id=t
   and m.athlete_id=a.athlete_id and m.target_event_id=e.id and m.status='approved')
$$;
revoke all on function public.coach_practice_exclusions_118 from public,anon,authenticated;
grant execute on function public.coach_practice_exclusions_118 to authenticated;
create or replace function sakura_private.off_day_roster_111(t uuid, a uuid, e uuid) returns boolean
language sql stable security invoker set search_path='' as $$
 select exists (
  select 1 from public.team_events ev
  join public.event_attendance att on att.team_id=ev.team_id and att.event_id=ev.id and att.athlete_id=a
  join public.practice_week_090 w on w.team_id=t and w.athlete_id=a
  join public.team_locations l on l.team_id=t and l.id=ev.calendar_location_id and l.is_active
  where ev.team_id=t and ev.id=e and ev.event_type='practice' and not ev.cancelled and ev.attendance_required
    and att.status='attending' and att.related_event_id is null
    and (w.days & (1 << extract(dow from ev.event_date)::int))=0
    and (l.practice_days is null or (l.practice_days & (1 << extract(dow from ev.event_date)::int))<>0)
    and not exists(select 1 from public.team_events c where c.team_id=t and c.calendar_closure and not c.cancelled
     and (c.calendar_location_id is null or c.calendar_location_id=l.id)
     and ev.event_date between c.event_date and coalesce(c.end_date,c.event_date))
    and not exists(select 1 from public.practice_absence_090 n where n.team_id=t and n.athlete_id=a and n.practice_date=ev.event_date)
 )
$$;
revoke all on function sakura_private.off_day_roster_111 from public,anon,authenticated;
