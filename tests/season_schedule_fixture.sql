-- Test doubles for the pre-0.37 team event columns and grants.
alter table public.team_events
 alter column id set default gen_random_uuid(),
 alter column cancelled set default false,
 add column end_date date,
 add column start_time time,
 add column end_time time,
 add column notes text;
alter table public.team_events enable row level security;
grant insert(team_id,title,event_type,event_date,end_date,start_time,end_time,location,notes,attendance_required),
 update(title,event_type,event_date,end_date,start_time,end_time,location,notes,attendance_required,cancelled)
 on public.team_events to authenticated;
create policy fixture_events_read on public.team_events for select to authenticated using(public.is_team_member(team_id));
create policy fixture_events_write on public.team_events for all to authenticated using(public.is_team_coach(team_id)) with check(public.is_team_coach(team_id));
create table public.notifications(team_id uuid,user_id uuid,notification_type text,title text,body text,reference_id uuid);

-- Existing team event notification behavior, read from the production catalog.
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
create trigger notify_team_event_change after insert or update on public.team_events
for each row execute function public.notify_team_event();
