-- Isolated review candidate only; no production or live beta execution.
begin;
do $guard$ begin
 if current_setting('sakura.isolated_external_team_test',true) is distinct from 'yes' or current_user<>'postgres'
 or to_regprocedure('sakura_external_provision_315.read_scope(uuid)') is null
 or to_regprocedure('public.create_team(text)') is not null then
  raise exception 'Isolated external-team review only'; end if;
 -- Exact catalog body preflight; refuse different legacy/merged trigger bodies.
 if (select md5(prosrc) from pg_proc where oid=to_regprocedure('private.log_attendance_history_v1()')) is distinct from '826f5f6ec42153755628ac707e91c5ff'
 or (select md5(prosrc) from pg_proc where oid=to_regprocedure('public.notify_attendance_change()')) is distinct from 'ec1cccba902c69803eddccfaa40a3b5d'
 or (select md5(prosrc) from pg_proc where oid=to_regprocedure('public.update_attendance_time()')) is distinct from 'b61fd694235d4b46350f2a13281cc47b'
 or not exists(select from pg_trigger where tgrelid='public.event_attendance'::regclass and tgname='attendance_history_v1' and tgfoid='private.log_attendance_history_v1()'::regprocedure and tgenabled='O')
 or not exists(select from pg_trigger where tgrelid='public.event_attendance'::regclass and tgname='notify_attendance_update' and tgfoid='public.notify_attendance_change()'::regprocedure and tgenabled='O')
 or not exists(select from pg_trigger where tgrelid='public.event_attendance'::regclass and tgname='attendance_time_update' and tgfoid='public.update_attendance_time()'::regprocedure and tgenabled='O') then
  raise exception 'Attendance trigger drift, review merged definition'; end if;
 if exists(select from pg_proc where oid in ('private.log_attendance_history_v1()'::regprocedure,'public.notify_attendance_change()'::regprocedure)
 and (not prosecdef or pg_get_userbyid(proowner)<>'postgres' or has_function_privilege('anon',oid,'EXECUTE') or has_function_privilege('authenticated',oid,'EXECUTE'))) then
  raise exception 'Attendance trigger ACL drift'; end if;
end $guard$;

-- Used only inside the guarded legacy trigger bodies. No browser EXECUTE.
-- Absence of a scoped grant returns false, preserving old team behaviour.
create function sakura_external_provision_315.is_scoped_response_actor(p_team uuid,p_event uuid,p_athlete uuid)
returns boolean language plpgsql stable security invoker set search_path='' as $body$
declare v_manager boolean; v_sites uuid[];
begin
 if not exists(select from sakura_external_provision_315.coach_receipts r
 where r.team_id=p_team and r.coach_id=auth.uid() and r.access_kind='location_coach' and r.revoked_at is null) then return false; end if;
 begin
  select sc.is_manager,sc.sites into strict v_manager,v_sites from sakura_external_provision_315.read_scope(p_team) sc;
 exception when insufficient_privilege then return false;
 end;
 return not v_manager and exists(select from public.team_events e
 join public.athlete_locations al on al.team_id=e.team_id and al.location_id=e.calendar_location_id and al.athlete_id=p_athlete
 join public.athletes a on a.team_id=al.team_id and a.id=al.athlete_id and a.status='active'
 where e.team_id=p_team and e.id=p_event and e.calendar_location_id=any(v_sites) and e.event_type='practice'
 and not e.cancelled and not e.calendar_closure and e.attendance_required
 and coalesce(to_jsonb(e)->>'joint_v1','false')='false');
end $body$;
revoke all on function sakura_external_provision_315.is_scoped_response_actor(uuid,uuid,uuid) from public,anon,authenticated,service_role;

-- Preserve exact legacy branches and only classify/notify the scoped actor
-- when a current verified grant matches both the event and athlete.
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
  when sakura_external_provision_315.is_scoped_response_actor(new.team_id,new.event_id,new.athlete_id) then 'coach'
  when exists(select 1 from public.athletes a where a.team_id=new.team_id and a.id=new.athlete_id and a.user_id=actor) then 'athlete'
  when exists(select 1 from public.parent_links l where l.team_id=new.team_id and l.athlete_id=new.athlete_id and l.parent_user_id=actor) then 'parent'
  else 'unknown' end;
 if kind='unknown' and exists(select from sakura_external_provision_315.coach_receipts r
  where r.team_id=new.team_id and r.coach_id=actor and r.access_kind='location_coach') then
  raise exception 'Invalid scoped response actor' using errcode='42501'; end if;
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
    AND m.user_id IS DISTINCT FROM auth.uid()
    AND (not sakura_external_provision_315.is_scoped_response_actor(NEW.team_id,NEW.event_id,NEW.athlete_id)
      or exists(select 1 from sakura_external_provision_315.receipts r where r.team_id=NEW.team_id and r.manager_id=m.user_id));
  END IF;

  RETURN NEW;
END;
$function$;

-- CREATE OR REPLACE retains the old function ACLs (including service_role on notify).

-- Limited ordinary-practice response update. Does NOT create/delete attendance,
-- change actual check-in, decide makeup, edit schedules, or widen old APIs.
create function public.external_location_set_response_315(
 p_team uuid,p_event uuid,p_athlete uuid,p_expected_updated_at timestamptz,p_expected_status text,p_expected_reason text,
 p_status text,p_reason text
) returns timestamptz language plpgsql security definer set search_path='' as $body$
declare v_user uuid:=auth.uid(); v_manager uuid; v_request uuid; v_site uuid; v_event public.team_events%rowtype;
 v_old public.event_attendance%rowtype; v_new_time timestamptz; v_reason text; v_is_manager boolean; v_sites uuid[];
begin
 if p_team is null or p_event is null or p_athlete is null or p_expected_updated_at is null or p_expected_status is null
 or p_status is null or p_status not in ('attending','absent') then raise exception 'Invalid response' using errcode='22023'; end if;
 v_reason:=case when p_status='attending' then null else nullif(pg_catalog.btrim(p_reason),'') end;
 if p_status='absent' and (v_reason is null or length(v_reason)>500) then raise exception 'Absence reason required' using errcode='22023'; end if;
 -- Lock the grant, actors and live session first. Revocation and scope writes
 -- cannot race beyond these locks. Never manufacture coach membership.
 select sc.is_manager,sc.sites into strict v_is_manager,v_sites from sakura_external_provision_315.read_scope(p_team) sc;
 if v_is_manager then raise exception 'Use manager workflow' using errcode='42501'; end if;
 select r.manager_id,r.request_id into v_manager,v_request
 from sakura_external_provision_315.coach_receipts r
 where r.team_id=p_team and r.coach_id=v_user and r.access_kind='location_coach' and r.revoked_at is null for share;
 if not found then raise exception 'Access unavailable' using errcode='42501'; end if;
 perform 1 from auth.users u join auth.sessions s on s.user_id=u.id where u.id=v_user
 and s.id::text=auth.jwt()->>'session_id' and (s.not_after is null or s.not_after>clock_timestamp())
 and u.email is not null and u.email_confirmed_at is not null and not u.is_anonymous and u.deleted_at is null
 and (u.banned_until is null or u.banned_until<=clock_timestamp()) for share of u,s;
 if not found then raise exception 'Access unavailable' using errcode='42501'; end if;
 perform 1 from public.team_members m join auth.users u on u.id=m.user_id
 join sakura_external_provision_315.receipts r on r.team_id=m.team_id and r.manager_id=m.user_id
 where m.team_id=p_team and m.user_id=v_manager and m.role='coach' and u.email is not null
 and u.email_confirmed_at is not null and not u.is_anonymous and u.deleted_at is null
 and (u.banned_until is null or u.banned_until<=clock_timestamp()) for share of m,u,r;
 if not found then raise exception 'Access unavailable' using errcode='42501'; end if;
 -- Existing makeup decision lock order starts with athlete, then event, response.
 -- No lock on makeup request rows; pending/approved records remain manager-only.
 perform 1 from public.athletes where team_id=p_team and id=p_athlete and status='active' for update;
 if not found then raise exception 'Access unavailable' using errcode='42501'; end if;
 select * into v_event from public.team_events e where e.team_id=p_team and e.id=p_event
 and e.calendar_location_id=any(v_sites) and e.event_type='practice' and not e.cancelled and not e.calendar_closure
 and e.attendance_required and e.event_date>=(now() at time zone 'Asia/Tokyo')::date
 and coalesce(to_jsonb(e)->>'joint_v1','false')='false' for share;
 if not found then raise exception 'Access unavailable' using errcode='42501'; end if;
 v_site:=v_event.calendar_location_id;
 perform 1 from public.team_locations l join sakura_external_provision_315.coach_location_scope s on s.location_id=l.id
 join public.athlete_locations al on al.team_id=l.team_id and al.location_id=l.id and al.athlete_id=p_athlete
 where l.team_id=p_team and l.id=v_site and l.is_active and s.request_id=v_request for share of l,s,al;
 if not found then raise exception 'Access unavailable' using errcode='42501'; end if;
 select * into v_old from public.event_attendance a where a.team_id=p_team and a.event_id=p_event and a.athlete_id=p_athlete for update;
 if not found or v_old.related_event_id is not null or exists(select from public.makeup_requests r
 where r.team_id=p_team and r.athlete_id=p_athlete and p_event in (r.source_event_id,r.target_event_id) and r.status in ('pending','approved')) then
  raise exception 'Existing ordinary response required; makeup uses manager workflow' using errcode='42501'; end if;
 -- Re-check after lock waits. A stale old row cannot silently overwrite another actor.
 if not sakura_external_provision_315.is_scoped_response_actor(p_team,p_event,p_athlete)
 or not exists(select from auth.sessions s where s.user_id=v_user and s.id::text=auth.jwt()->>'session_id'
 and (s.not_after is null or s.not_after>clock_timestamp())) then raise exception 'Access unavailable' using errcode='42501'; end if;
 if (v_old.updated_at,v_old.status,v_old.reason) is distinct from (p_expected_updated_at,p_expected_status,p_expected_reason) then
  raise exception 'Response changed; reload before retry' using errcode='PT409'; end if;
 if (v_old.status,v_old.reason) is not distinct from (p_status,v_reason) then return v_old.updated_at; end if;
 update public.event_attendance a set status=p_status,reason=v_reason
 where a.team_id=p_team and a.event_id=p_event and a.athlete_id=p_athlete returning a.updated_at into v_new_time;
 return v_new_time;
end $body$;
revoke all on function public.external_location_set_response_315(uuid,uuid,uuid,timestamptz,text,text,text,text) from public,anon,authenticated,service_role;
grant execute on function public.external_location_set_response_315(uuid,uuid,uuid,timestamptz,text,text,text,text) to authenticated;
commit;
