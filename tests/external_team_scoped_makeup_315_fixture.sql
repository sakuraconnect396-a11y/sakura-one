-- Isolated subset with exact live definitions; no actual rows or account data.
alter table public.makeup_requests alter column status set default 'pending';
alter table public.makeup_requests add column requested_by uuid not null references auth.users;
alter table public.makeup_requests add column requested_at timestamptz not null default now();
alter table public.makeup_requests add column decided_by uuid references auth.users;
alter table public.makeup_requests add column decided_at timestamptz;
alter table public.makeup_requests add check(source_event_id<>target_event_id);
alter table public.makeup_requests add check((status='pending' and decided_by is null and decided_at is null) or (status<>'pending' and decided_by is not null and decided_at is not null));
alter table public.makeup_requests add foreign key(team_id,athlete_id) references public.athletes(team_id,id);
alter table public.makeup_requests add foreign key(team_id,source_event_id) references public.team_events(team_id,id);
alter table public.makeup_requests add foreign key(team_id,target_event_id) references public.team_events(team_id,id);
create unique index makeup_one_active_source on public.makeup_requests(team_id,athlete_id,source_event_id) where status in ('pending','approved');
create unique index makeup_one_active_target on public.makeup_requests(team_id,athlete_id,target_event_id) where status in ('pending','approved');
alter table public.makeup_requests enable row level security;
revoke all on public.makeup_requests from public,anon,authenticated,service_role;
grant select on public.makeup_requests to authenticated;
create table public.practice_absence_090(team_id uuid not null,athlete_id uuid not null,practice_date date not null,primary key(team_id,athlete_id,practice_date));
create schema if not exists sakura_private;
revoke all on schema sakura_private from public,anon;
grant usage on schema sakura_private to authenticated;
CREATE OR REPLACE FUNCTION public.can_manage_attendance(p_team_id uuid, p_athlete_id uuid)
 RETURNS boolean
 LANGUAGE sql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
  SELECT public.is_team_member(p_team_id)
  AND EXISTS (
    SELECT 1 FROM public.athletes a
    WHERE a.team_id = p_team_id
    AND a.id = p_athlete_id
    AND a.status = 'active'
    AND (
      a.user_id = auth.uid()
      OR EXISTS (
        SELECT 1 FROM public.parent_links p
        WHERE p.team_id = a.team_id
        AND p.athlete_id = a.id
        AND p.parent_user_id = auth.uid()
      )
    )
  );
$function$
;

CREATE OR REPLACE FUNCTION sakura_private.off_day_roster_111(t uuid, a uuid, e uuid)
 RETURNS boolean
 LANGUAGE sql
 STABLE
 SET search_path TO ''
AS $function$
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
$function$
;

CREATE OR REPLACE FUNCTION sakura_private.check_makeup_events(p_team uuid, p_athlete uuid, p_source uuid, p_target uuid)
 RETURNS void
 LANGUAGE plpgsql
 SET search_path TO ''
AS $function$
begin
 if not exists(
  select 1 from public.team_events e where e.team_id=p_team and e.id=p_source
  and e.event_type='practice' and not e.cancelled and e.attendance_required
 ) then raise exception 'Absence required'; end if;
 if not exists(select 1 from public.team_events e where e.team_id=p_team and e.id=p_target and e.event_type in ('practice','makeup') and not e.cancelled and e.attendance_required and e.event_date >= (now() at time zone 'Asia/Tokyo')::date) then raise exception 'Invalid target'; end if;
 if exists(select 1 from public.event_attendance a where a.team_id=p_team and a.event_id=p_target and a.athlete_id=p_athlete) and not sakura_private.off_day_roster_111(p_team,p_athlete,p_target) then raise exception 'Already assigned to target'; end if;
end $function$
;

CREATE OR REPLACE FUNCTION sakura_private.submit_makeup(p_team uuid, p_athlete uuid, p_source uuid, p_target uuid)
 RETURNS uuid
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
declare rid uuid;
begin
 if auth.uid() is null or not coalesce(public.can_manage_attendance(p_team,p_athlete),false) then
  raise exception 'Access denied';
 end if;
 if p_source is null or p_target is null or p_source=p_target then raise exception 'Invalid event'; end if;
 perform 1 from public.event_attendance a
 where a.team_id=p_team and a.athlete_id=p_athlete and a.event_id=p_source and a.status='absent'
 for update of a;
 if not found then raise exception 'Absence required'; end if;
 perform sakura_private.check_makeup_events(p_team,p_athlete,p_source,p_target);
 insert into public.makeup_requests(team_id,athlete_id,source_event_id,target_event_id,requested_by)
 values(p_team,p_athlete,p_source,p_target,auth.uid()) returning id into rid;
 insert into public.notifications(team_id,user_id,notification_type,title,body,reference_id)
 select p_team,m.user_id,'attendance','振替希望の連絡','振替申請をご確認ください。',rid
 from public.team_members m where m.team_id=p_team and m.role='coach';
 -- Earlier checks can predate a lock wait. Reject the whole transaction,
 -- including attendance and notification writes, if access was withdrawn.
 if not coalesce(public.can_manage_attendance(p_team,p_athlete),false) then
  raise exception 'Access denied';
 end if;
 -- A cancellation or target assignment can commit while notifications wait.
 perform sakura_private.check_makeup_events(p_team,p_athlete,p_source,p_target);
 return rid;
end $function$
;

CREATE OR REPLACE FUNCTION sakura_private.decide_makeup(p_team uuid, p_request uuid, p_approve boolean)
 RETURNS text
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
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
end $function$
;

CREATE OR REPLACE FUNCTION public.submit_makeup_request(p_team uuid, p_athlete uuid, p_source uuid, p_target uuid)
 RETURNS uuid
 LANGUAGE sql
 SET search_path TO ''
AS $function$
 select sakura_private.submit_makeup(p_team,p_athlete,p_source,p_target)
$function$
;

CREATE OR REPLACE FUNCTION public.decide_makeup_request(p_team uuid, p_request uuid, p_approve boolean)
 RETURNS text
 LANGUAGE sql
 SET search_path TO ''
AS $function$
 select sakura_private.decide_makeup(p_team,p_request,p_approve)
$function$
;

create policy makeup_read on public.makeup_requests for select to authenticated using(public.is_team_coach(team_id) or public.can_manage_attendance(team_id,athlete_id));
revoke all on function sakura_private.off_day_roster_111(uuid,uuid,uuid),sakura_private.check_makeup_events(uuid,uuid,uuid,uuid),sakura_private.submit_makeup(uuid,uuid,uuid,uuid),sakura_private.decide_makeup(uuid,uuid,boolean),public.submit_makeup_request(uuid,uuid,uuid,uuid),public.decide_makeup_request(uuid,uuid,boolean),public.can_manage_attendance(uuid,uuid) from public,anon,authenticated,service_role;
grant execute on function sakura_private.submit_makeup(uuid,uuid,uuid,uuid),sakura_private.decide_makeup(uuid,uuid,boolean),public.submit_makeup_request(uuid,uuid,uuid,uuid),public.decide_makeup_request(uuid,uuid,boolean),public.can_manage_attendance(uuid,uuid) to authenticated;
grant execute on function public.submit_makeup_request(uuid,uuid,uuid,uuid),public.decide_makeup_request(uuid,uuid,boolean),public.can_manage_attendance(uuid,uuid) to service_role;
CREATE OR REPLACE FUNCTION sakura_private.check_practice_class_v1()
 RETURNS trigger
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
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
end $function$;
revoke all on function sakura_private.check_practice_class_v1() from public,anon,authenticated,service_role;
create constraint trigger check_practice_class_v1 after insert on public.event_attendance deferrable initially deferred for each row execute function sakura_private.check_practice_class_v1();
