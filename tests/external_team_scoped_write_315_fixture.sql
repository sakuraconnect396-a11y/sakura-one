-- Minimal actual-shape fixture and three exact read-only catalog trigger bodies.
alter table public.athletes add column user_id uuid references auth.users;
alter table public.event_attendance add column updated_by uuid references auth.users;
alter table public.event_attendance add check(status in ('attending','absent','undecided'));
alter table public.event_attendance add check(status<>'absent' or length(btrim(reason))>0 and reason is not null);
create table public.parent_links(team_id uuid not null,athlete_id uuid not null,parent_user_id uuid not null,primary key(team_id,athlete_id,parent_user_id));
create table public.makeup_requests(id uuid primary key default gen_random_uuid(),team_id uuid not null,athlete_id uuid not null,source_event_id uuid not null,target_event_id uuid not null,status text not null check(status in ('pending','approved','rejected')));
create table private.attendance_history_v1(id bigint generated always as identity primary key,team_id uuid not null,event_id uuid not null,athlete_id uuid not null,changed_at timestamptz not null default clock_timestamp(),actor_id uuid,actor_role text not null check(actor_role in ('athlete','parent','coach','system','unknown')),previous_status text not null,status text not null,reason text);
alter table private.attendance_history_v1 enable row level security;
revoke all on private.attendance_history_v1 from public,anon,authenticated,service_role;
create table public.notifications(id uuid primary key default gen_random_uuid(),team_id uuid not null references teams,user_id uuid not null references auth.users,notification_type text not null,title text not null,body text not null,reference_id uuid);
alter table public.notifications enable row level security;
grant select on public.notifications to authenticated;
create policy own_notice on public.notifications for select to authenticated using(user_id=auth.uid());
CREATE OR REPLACE FUNCTION private.log_attendance_history_v1()
 RETURNS trigger
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
declare actor uuid:=auth.uid(); kind text;
begin
 -- Target registration is not an answer; only record changes to an existing answer.
 if (old.status,old.reason) is not distinct from (new.status,new.reason) then return new; end if;
 kind:=case
  when actor is null then 'system'
  when public.is_team_coach(new.team_id) then 'coach'
  when exists(select 1 from public.athletes a where a.team_id=new.team_id and a.id=new.athlete_id and a.user_id=actor) then 'athlete'
  when exists(select 1 from public.parent_links l where l.team_id=new.team_id and l.athlete_id=new.athlete_id and l.parent_user_id=actor) then 'parent'
  else 'unknown' end;
 insert into private.attendance_history_v1(team_id,event_id,athlete_id,actor_id,actor_role,previous_status,status,reason)
 values(new.team_id,new.event_id,new.athlete_id,actor,kind,old.status,new.status,new.reason);
 return new;
end $function$;

CREATE OR REPLACE FUNCTION public.notify_attendance_change()
 RETURNS trigger
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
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
$function$;

CREATE OR REPLACE FUNCTION public.update_attendance_time()
 RETURNS trigger
 LANGUAGE plpgsql
 SET search_path TO ''
AS $function$
BEGIN
  NEW.updated_at := now();
  NEW.updated_by := auth.uid();

  IF NEW.status = 'attending' THEN
    NEW.reason := NULL;
  END IF;

  RETURN NEW;
END;
$function$;

revoke all on function private.log_attendance_history_v1(),public.notify_attendance_change(),public.update_attendance_time() from public,anon,authenticated,service_role;
grant execute on function public.notify_attendance_change(),public.update_attendance_time() to service_role;
create trigger attendance_time_update before update on public.event_attendance for each row execute function public.update_attendance_time();
create trigger attendance_history_v1 after update of status,reason on public.event_attendance for each row execute function private.log_attendance_history_v1();
create trigger notify_attendance_update after update on public.event_attendance for each row execute function public.notify_attendance_change();

-- Reconstructed legacy family authorization for regression only.
create function public.fixture_attendance_family(t uuid,a uuid) returns boolean language sql stable security definer set search_path='' as $$
 select exists(select from public.athletes x join public.team_members m on m.team_id=x.team_id and m.user_id=auth.uid()
 where x.team_id=t and x.id=a and x.status='active' and ((m.role='athlete' and x.user_id=auth.uid()) or
 (m.role='parent' and exists(select from public.parent_links l where l.team_id=t and l.athlete_id=a and l.parent_user_id=auth.uid()))))
$$;
revoke all on function public.fixture_attendance_family(uuid,uuid) from public,anon,service_role;
grant execute on function public.fixture_attendance_family(uuid,uuid) to authenticated;
create policy fixture_family_read on public.event_attendance for select to authenticated using(public.fixture_attendance_family(team_id,athlete_id));
create policy fixture_family_update on public.event_attendance for update to authenticated using(public.fixture_attendance_family(team_id,athlete_id)) with check(public.fixture_attendance_family(team_id,athlete_id));
