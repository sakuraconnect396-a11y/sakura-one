-- Isolated review candidate for single ordinary practices only.
begin;
do $guard$ begin
 if current_setting('sakura.isolated_external_team_test',true) is distinct from 'yes' or current_user<>'postgres'
 or to_regprocedure('sakura_external_provision_315.read_scope(uuid)') is null
 or to_regprocedure('public.create_team(text)') is not null then
  raise exception 'Isolated external-team review only'; end if;
 if (select md5(prosrc) from pg_proc where oid=to_regprocedure('public.practice_roster_v1()')) is distinct from 'ea05f7c49b2b9f54230a2c2d5f3646cf'
 or (select md5(prosrc) from pg_proc where oid=to_regprocedure('public.notify_team_event()')) is distinct from '9df99dde9df988e4cafc2f9840e7f870'
 or (select md5(prosrc) from pg_proc where oid=to_regprocedure('public.register_event_athletes(uuid,uuid,uuid[])')) is distinct from '7002b840fcb44de0a486a60b5da597e6'
 or (select md5(prosrc) from pg_proc where oid=to_regprocedure('private.prevent_duplicate_team_event_037()')) is distinct from 'f51c15c6bc2d4d3fccfabb8fc33d3035' then
  raise exception 'Event trigger drift; review merged definitions'; end if;
 if exists(select from pg_proc where oid in ('public.practice_roster_v1()'::regprocedure,'public.notify_team_event()'::regprocedure)
 and (pg_get_userbyid(proowner)<>'postgres' or has_function_privilege('anon',oid,'EXECUTE') or has_function_privilege('authenticated',oid,'EXECUTE'))) then
  raise exception 'Event trigger ACL drift'; end if;
end $guard$;
create table sakura_external_provision_315.event_receipts(
 request_id uuid primary key,event_id uuid not null unique,team_id uuid not null,grant_id uuid not null references sakura_external_provision_315.coach_receipts(request_id),actor_id uuid not null,
 location_id uuid not null,practice_date date not null,title text not null,start_time time not null,end_time time not null,notes text
);
create table sakura_external_provision_315.event_targets(
 request_id uuid not null references sakura_external_provision_315.event_receipts(request_id),athlete_id uuid not null,primary key(request_id,athlete_id)
);
alter table sakura_external_provision_315.event_receipts enable row level security;
alter table sakura_external_provision_315.event_targets enable row level security;
revoke all on sakura_external_provision_315.event_receipts,sakura_external_provision_315.event_targets from public,anon,authenticated,service_role;

-- Legacy events keep their original member rules. Scoped events require the
-- manager/explicit full coach or an active, currently eligible, originally selected athlete/guardian.
-- Role is checked explicitly; mere knowledge of an event id is not enough.
create function sakura_external_provision_315.event_member_allowed(p_team uuid,p_event uuid,p_user uuid)
returns boolean language sql stable security invoker set search_path='' as $body$
 select not exists(select from sakura_external_provision_315.event_receipts r where r.team_id=p_team and r.event_id=p_event)
 or (exists(select from auth.users u where u.id=p_user and u.email is not null and u.email_confirmed_at is not null
 and not u.is_anonymous and u.deleted_at is null and (u.banned_until is null or u.banned_until<=statement_timestamp()))
 and (exists(select from public.team_members m where m.team_id=p_team and m.user_id=p_user and m.role='coach')
 or exists(select from sakura_external_provision_315.event_receipts r
 join sakura_external_provision_315.event_targets t on t.request_id=r.request_id
 join public.athletes a on a.team_id=r.team_id and a.id=t.athlete_id and a.status='active'
 join public.athlete_locations al on al.team_id=a.team_id and al.athlete_id=a.id and al.location_id=r.location_id
 join public.team_locations l on l.team_id=al.team_id and l.id=al.location_id and l.is_active
 join public.practice_week_090 w on w.team_id=a.team_id and w.athlete_id=a.id
 join public.team_members m on m.team_id=a.team_id and m.user_id=p_user
 where r.team_id=p_team and r.event_id=p_event
 and (w.days & (1<<extract(dow from r.practice_date)::int))<>0
 and (l.practice_days & (1<<extract(dow from r.practice_date)::int))<>0
 and ((m.role='athlete' and a.user_id=m.user_id) or (m.role='parent' and exists(select from public.parent_links p
 where p.team_id=a.team_id and p.athlete_id=a.id and p.parent_user_id=m.user_id))))))
$body$;
revoke all on function sakura_external_provision_315.event_member_allowed(uuid,uuid,uuid) from public,anon,authenticated,service_role;
create function sakura_external_provision_315.event_read_allowed(p_team uuid,p_event uuid)
returns boolean language sql stable security definer set search_path='' as $body$
 select not exists(select from sakura_external_provision_315.event_receipts r where r.team_id=p_team and r.event_id=p_event)
 or (exists(select from auth.sessions s where s.user_id=auth.uid() and s.id::text=auth.jwt()->>'session_id'
 and coalesce(auth.jwt()->>'is_anonymous','false')='false' and (s.not_after is null or s.not_after>statement_timestamp()))
 and sakura_external_provision_315.event_member_allowed(p_team,p_event,auth.uid()))
$body$;
revoke all on function sakura_external_provision_315.event_read_allowed(uuid,uuid) from public,anon,authenticated,service_role;
grant execute on function sakura_external_provision_315.event_read_allowed(uuid,uuid) to authenticated;
-- Restrictive rules only narrow rows created by this isolated workflow. The
-- base member/own-response/notification policies remain required.
create policy scoped_event_315 on public.team_events as restrictive for select to authenticated
 using(sakura_external_provision_315.event_read_allowed(team_id,id));
create policy scoped_event_response_315 on public.event_attendance as restrictive for all to authenticated
 using(sakura_external_provision_315.event_read_allowed(team_id,event_id))
 with check(sakura_external_provision_315.event_read_allowed(team_id,event_id));
create policy scoped_event_notice_315 on public.notifications as restrictive for select to authenticated
 using(notification_type is distinct from 'event' or reference_id is null or sakura_external_provision_315.event_read_allowed(team_id,reference_id));

CREATE OR REPLACE FUNCTION public.practice_roster_v1()
 RETURNS trigger
 LANGUAGE plpgsql
 SECURITY DEFINER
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
    if exists(select from sakura_external_provision_315.event_receipts r where r.team_id=new.team_id and r.event_id=new.id) then
      -- This path is only used by the guarded scoped create RPC. Never call the
      -- broad legacy registration endpoint or manufacture a coach membership.
      if tg_op<>'INSERT' then raise exception 'Scoped event roster is immutable'; end if;
      if not exists(select from sakura_external_provision_315.event_receipts r where r.team_id=new.team_id and r.event_id=new.id and r.actor_id=auth.uid()) then raise exception 'Scoped event actor mismatch' using errcode='42501'; end if;
      insert into public.event_attendance(team_id,event_id,athlete_id,status,updated_by)
       select new.team_id,new.id,t.athlete_id,'attending',auth.uid()
       from sakura_external_provision_315.event_targets t
       join sakura_external_provision_315.event_receipts r on r.request_id=t.request_id
       where r.team_id=new.team_id and r.event_id=new.id and r.actor_id=auth.uid();
    else
      perform public.register_event_athletes(new.team_id,new.id,ids);
    end if;
  end if;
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
  AND m.user_id IS DISTINCT FROM auth.uid()
  AND sakura_external_provision_315.event_member_allowed(NEW.team_id,NEW.id,m.user_id);

  RETURN NEW;
END;
$function$;

-- A receipt's date/site/roster cannot be reinterpreted by legacy update.
-- Manager may update text/times or cancel; changes of occurrence/target require
-- a dedicated audited workflow, not a silent move or delete.
-- Prevent older full-coach registration/approval RPCs from accidentally
-- broadening this immutable target set. Reassignment and makeup need a later
-- explicit reviewed target workflow. Existing events remain unchanged.
create function sakura_external_provision_315.guard_scoped_event_response() returns trigger
language plpgsql security definer set search_path='' as $body$
begin
 if tg_op='DELETE' then
  if exists(select from sakura_external_provision_315.event_receipts r where r.team_id=old.team_id and r.event_id=old.event_id) then
   raise exception 'Scoped response must not be deleted' using errcode='42501'; end if;
  return old;
 end if;
 if exists(select from sakura_external_provision_315.event_receipts r where r.team_id=new.team_id and r.event_id=new.event_id)
 and not exists(select from sakura_external_provision_315.event_receipts r
 join sakura_external_provision_315.event_targets t on t.request_id=r.request_id
 where r.team_id=new.team_id and r.event_id=new.event_id and t.athlete_id=new.athlete_id) then
  raise exception 'Scoped event target cannot be broadened' using errcode='42501'; end if;
 if tg_op='UPDATE' and exists(select from sakura_external_provision_315.event_receipts r where r.team_id=old.team_id and r.event_id=old.event_id)
 and (old.team_id,old.event_id,old.athlete_id) is distinct from (new.team_id,new.event_id,new.athlete_id) then
  raise exception 'Scoped response identity is immutable' using errcode='42501'; end if;
 return new;
end $body$;
revoke all on function sakura_external_provision_315.guard_scoped_event_response() from public,anon,authenticated,service_role;
create trigger guard_scoped_event_response_315 before insert or update or delete on public.event_attendance for each row execute function sakura_external_provision_315.guard_scoped_event_response();

create function sakura_external_provision_315.freeze_scoped_event() returns trigger
language plpgsql security definer set search_path='' as $body$
begin
 if exists(select from sakura_external_provision_315.event_receipts r where r.team_id=old.team_id and r.event_id=old.id) then
  if tg_op='DELETE' then raise exception 'Scoped event must not be deleted' using errcode='42501'; end if;
  if (old.team_id,old.id,old.event_type,old.calendar_location_id,old.location,old.event_date,old.end_date,old.attendance_required,old.calendar_closure)
     is distinct from (new.team_id,new.id,new.event_type,new.calendar_location_id,new.location,new.event_date,new.end_date,new.attendance_required,new.calendar_closure)
  or (to_jsonb(old)->>'joint_v1') is distinct from (to_jsonb(new)->>'joint_v1') then raise exception 'Scoped event occurrence is immutable' using errcode='42501'; end if;
 end if;
 if tg_op='DELETE' then return old; end if;
 return new;
end $body$;
revoke all on function sakura_external_provision_315.freeze_scoped_event() from public,anon,authenticated,service_role;
create trigger freeze_scoped_event_315 before update or delete on public.team_events for each row execute function sakura_external_provision_315.freeze_scoped_event();

create function public.external_location_create_practice_315(
 p_request uuid,p_event uuid,p_team uuid,p_location uuid,p_date date,p_title text,p_start time,p_end time,p_notes text
) returns uuid language plpgsql security definer set search_path='' as $body$
declare v_user uuid:=auth.uid(); v_manager boolean; v_sites uuid[]; v_request uuid; v_rep uuid; v_name text;
 v_prev sakura_external_provision_315.event_receipts%rowtype; v_title text:=btrim(p_title); v_notes text:=nullif(btrim(p_notes),'');
 v_bit int; v_athletes uuid[];
begin
 if p_request is null or p_event is null or p_request='00000000-0000-0000-0000-000000000000'::uuid or p_event='00000000-0000-0000-0000-000000000000'::uuid or p_team is null or p_location is null or p_date is null
 or p_date<(now() at time zone 'Asia/Tokyo')::date or p_date>(now() at time zone 'Asia/Tokyo')::date+366
 or v_title is null or length(v_title) not between 1 and 120 or coalesce(length(v_notes),0)>2000
 or p_start is null or p_end is null or p_end<=p_start then raise exception 'Invalid practice' using errcode='22023'; end if;
 select sc.is_manager,sc.sites into strict v_manager,v_sites from sakura_external_provision_315.read_scope(p_team) sc;
 if v_manager or not p_location=any(v_sites) then raise exception 'Access unavailable' using errcode='42501'; end if;
 select r.manager_id,r.request_id into v_rep,v_request from sakura_external_provision_315.coach_receipts r
 where r.team_id=p_team and r.coach_id=v_user and r.access_kind='location_coach' and r.revoked_at is null for share;
 if not found then raise exception 'Access unavailable' using errcode='42501'; end if;
 perform 1 from auth.users u join auth.sessions s on s.user_id=u.id where u.id=v_user and s.id::text=auth.jwt()->>'session_id'
 and (s.not_after is null or s.not_after>clock_timestamp()) and u.email_confirmed_at is not null and u.email is not null
 and not u.is_anonymous and u.deleted_at is null and (u.banned_until is null or u.banned_until<=clock_timestamp()) for share of u,s;
 if not found then raise exception 'Access unavailable' using errcode='42501'; end if;
 perform 1 from public.team_members m join auth.users u on u.id=m.user_id where m.team_id=p_team and m.user_id=v_rep and m.role='coach'
 and u.email_confirmed_at is not null and u.email is not null and not u.is_anonymous and u.deleted_at is null
 and (u.banned_until is null or u.banned_until<=clock_timestamp()) for share of m,u;
 if not found then raise exception 'Access unavailable' using errcode='42501'; end if;
 perform pg_advisory_xact_lock(hashtextextended('external_practice_315:'||p_request::text,0));
 v_bit:=1<<extract(dow from p_date)::int;
 select l.name into v_name from public.team_locations l join sakura_external_provision_315.coach_location_scope s on s.location_id=l.id
 where l.team_id=p_team and l.id=p_location and s.request_id=v_request and l.is_active and (l.practice_days&v_bit)<>0 for share of l,s;
 if not found then raise exception 'Configured active practice weekday required' using errcode='42501'; end if;
 select * into v_prev from sakura_external_provision_315.event_receipts r where r.request_id=p_request for update;
 if found then
  if v_prev.grant_id is distinct from v_request or (v_prev.event_id,v_prev.team_id,v_prev.actor_id,v_prev.location_id,v_prev.practice_date,v_prev.title,v_prev.start_time,v_prev.end_time,v_prev.notes)
  is distinct from (p_event,p_team,v_user,p_location,p_date,v_title,p_start,p_end,v_notes)
  or not exists(select from public.team_events e where e.team_id=p_team and e.id=p_event and not e.cancelled
    and e.title=v_title and e.notes is not distinct from v_notes and e.start_time=p_start and e.end_time=p_end)
  then raise exception 'Practice request conflict or changed' using errcode='PT409'; end if;
  return p_event;
 end if;
 if exists(select from public.team_events where id=p_event) or exists(select from sakura_external_provision_315.event_receipts where event_id=p_event) then raise exception 'Practice identifier conflict' using errcode='PT409'; end if;
 if exists(select from public.team_events e where e.team_id=p_team and e.calendar_closure and not e.cancelled
 and (e.calendar_location_id is null or e.calendar_location_id=p_location) and p_date between e.event_date and coalesce(e.end_date,e.event_date))
 then raise exception 'Practice day is closed' using errcode='22023'; end if;
 -- Do not guess unknown attendance weekdays, or count a multi-location athlete
 -- twice when both sites have the registered weekday. Manager must resolve those.
 perform 1 from public.athletes a join public.athlete_locations al on al.team_id=a.team_id and al.athlete_id=a.id
 where a.team_id=p_team and al.location_id=p_location and a.status='active' order by a.id for share of a,al;
 perform 1 from public.practice_week_090 w join public.athlete_locations al on al.team_id=w.team_id and al.athlete_id=w.athlete_id
 where w.team_id=p_team and al.location_id=p_location order by w.athlete_id for share of w;
 if exists(select from public.athletes a join public.athlete_locations al on al.team_id=a.team_id and al.athlete_id=a.id
 left join public.practice_week_090 w on w.team_id=a.team_id and w.athlete_id=a.id
 where a.team_id=p_team and a.status='active' and al.location_id=p_location and (w.athlete_id is null or w.days=0))
 then raise exception 'Configure athlete practice weekdays first' using errcode='22023'; end if;
 select array_agg(a.id order by a.id) into v_athletes from public.athletes a join public.athlete_locations al
 on al.team_id=a.team_id and al.athlete_id=a.id join public.practice_week_090 w on w.team_id=a.team_id and w.athlete_id=a.id
 where a.team_id=p_team and a.status='active' and al.location_id=p_location and (w.days&v_bit)<>0;
 if coalesce(cardinality(v_athletes),0)=0 then raise exception 'No registered athletes for weekday' using errcode='22023'; end if;
 if exists(select from public.athlete_locations al join public.team_locations l on l.team_id=al.team_id and l.id=al.location_id
 where al.team_id=p_team and al.athlete_id=any(v_athletes) and l.id<>p_location and l.is_active and (l.practice_days&v_bit)<>0) then
 raise exception 'Resolve overlapping attending locations first' using errcode='22023'; end if;
 -- Check authorization after lock waits, including session expiry.
 select sc.is_manager,sc.sites into strict v_manager,v_sites from sakura_external_provision_315.read_scope(p_team) sc;
 if v_manager or not p_location=any(v_sites) or not exists(select from auth.sessions s where s.user_id=v_user and s.id::text=auth.jwt()->>'session_id' and (s.not_after is null or s.not_after>clock_timestamp()))
 then raise exception 'Access unavailable' using errcode='42501'; end if;
 insert into sakura_external_provision_315.event_receipts values(p_request,p_event,p_team,v_request,v_user,p_location,p_date,v_title,p_start,p_end,v_notes);
 insert into sakura_external_provision_315.event_targets select p_request,x from unnest(v_athletes) x;
 insert into public.team_events(id,team_id,title,event_type,event_date,end_date,start_time,end_time,calendar_location_id,location,notes,attendance_required,cancelled,calendar_closure)
 values(p_event,p_team,v_title,'practice',p_date,p_date,p_start,p_end,p_location,v_name,v_notes,true,false,false);
 return p_event;
end $body$;
revoke all on function public.external_location_create_practice_315(uuid,uuid,uuid,uuid,date,text,time,time,text) from public,anon,authenticated,service_role;
grant execute on function public.external_location_create_practice_315(uuid,uuid,uuid,uuid,date,text,time,time,text) to authenticated;
commit;
