-- Review-only scoped practice edits; no live deployment. Occurrence identity,
-- original roster and approved guests remain immutable. No deletion/reopening.
begin;
do $guard$ begin
 if current_setting('sakura.isolated_external_team_test',true) is distinct from 'yes' or current_user<>'postgres'
 or to_regprocedure('sakura_external_provision_315.scoped_makeup_touches(uuid,uuid,uuid)') is null
 or to_regprocedure('public.create_team(text)') is not null then raise exception 'Isolated external-team review only'; end if;
 if (select md5(prosrc) from pg_proc where oid=to_regprocedure('sakura_private.submit_makeup(uuid,uuid,uuid,uuid)')) is distinct from 'c20da31b9524b8bfbe6efc23ae03a610'
 or (select md5(prosrc) from pg_proc where oid=to_regprocedure('sakura_private.decide_makeup(uuid,uuid,boolean)')) is distinct from '41bdd76f3299cb9a5dd83ea77c3c7363'
 then raise exception 'Merged makeup workflow drift'; end if;
 if exists(select from pg_proc where oid in ('sakura_private.submit_makeup(uuid,uuid,uuid,uuid)'::regprocedure,'sakura_private.decide_makeup(uuid,uuid,boolean)'::regprocedure)
 and (pg_get_userbyid(proowner)<>'postgres' or not has_function_privilege('authenticated',oid,'EXECUTE') or has_function_privilege('anon',oid,'EXECUTE') or has_function_privilege('service_role',oid,'EXECUTE'))) then raise exception 'Makeup ACL drift'; end if;
end $guard$;
CREATE OR REPLACE FUNCTION sakura_private.submit_makeup(p_team uuid, p_athlete uuid, p_source uuid, p_target uuid)
 RETURNS uuid
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
declare rid uuid; scoped boolean;
begin
 if auth.uid() is null or not coalesce(public.can_manage_attendance(p_team,p_athlete),false) then
  raise exception 'Access denied';
 end if;
 if p_source is null or p_target is null or p_source=p_target then raise exception 'Invalid event'; end if;
 scoped:=sakura_external_provision_315.scoped_makeup_touches(p_team,p_source,p_target);
 if scoped then
  -- Coordinate requests with cancellation; lock order matches approval and
  -- attendance writes (athlete -> ordered occurrences -> source response).
  if not sakura_external_provision_315.makeup_session(auth.uid()) or not sakura_external_provision_315.makeup_family(p_team,p_athlete,auth.uid()) then raise exception 'Access unavailable' using errcode='42501'; end if;
  perform 1 from public.athletes where team_id=p_team and id=p_athlete and status='active' for update;
  if not found then raise exception 'Inactive athlete'; end if;
  perform 1 from public.team_events where team_id=p_team and id in (p_source,p_target) order by id for update;
 end if;
 perform 1 from public.event_attendance a
 where a.team_id=p_team and a.athlete_id=p_athlete and a.event_id=p_source and a.status='absent'
 for update of a;
 if not found then raise exception 'Absence required'; end if;
 perform sakura_private.check_makeup_events(p_team,p_athlete,p_source,p_target);
 if scoped then
  if not sakura_external_provision_315.makeup_session(auth.uid()) then raise exception 'Access unavailable' using errcode='42501'; end if;
  perform sakura_external_provision_315.validate_scoped_makeup(p_team,p_athlete,p_source,p_target,auth.uid());
 end if;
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
 if scoped then
  if not sakura_external_provision_315.makeup_session(auth.uid()) then raise exception 'Access unavailable' using errcode='42501'; end if;
  perform sakura_external_provision_315.validate_scoped_makeup(p_team,p_athlete,p_source,p_target,auth.uid());
 end if;
 return rid;
end $function$
;
CREATE OR REPLACE FUNCTION sakura_private.decide_makeup(p_team uuid, p_request uuid, p_approve boolean)
 RETURNS text
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
declare r public.makeup_requests%rowtype; result_status text; scoped boolean; target_receipt uuid;
begin
 if auth.uid() is null or not coalesce(public.is_team_coach(p_team),false) then raise exception 'Access denied'; end if;
 if p_approve is null then raise exception 'Decision required'; end if;
 select * into r from public.makeup_requests where team_id=p_team and id=p_request for update;
 if not found or r.status<>'pending' then raise exception 'No pending request'; end if;
 scoped:=sakura_external_provision_315.scoped_makeup_touches(p_team,r.source_event_id,r.target_event_id);
 if scoped then perform sakura_external_provision_315.lock_makeup_actor(p_team,r.athlete_id,case when p_approve then r.requested_by end,auth.uid()); end if;
 if p_approve then
  perform 1 from public.athletes where team_id=p_team and id=r.athlete_id and status='active' for update;
  if not found then raise exception 'Inactive athlete'; end if;
  if scoped then
   perform 1 from public.team_events where team_id=p_team and id in (r.source_event_id,r.target_event_id) order by id for update;
  end if;
  perform 1 from public.team_events where team_id=p_team and id=r.source_event_id and event_type='practice' and not cancelled and attendance_required for update;
  if not found then raise exception 'Invalid source'; end if;
  perform 1 from public.team_events where team_id=p_team and id=r.target_event_id and event_type in ('practice','makeup') and not cancelled and attendance_required and event_date >= (now() at time zone 'Asia/Tokyo')::date for update;
  if not found then raise exception 'Invalid target'; end if;
  perform 1 from public.event_attendance where team_id=p_team and event_id=r.source_event_id and athlete_id=r.athlete_id and status='absent' for update;
  if not found then raise exception 'Absence required'; end if;
  if scoped then
   select x.request_id into target_receipt from sakura_external_provision_315.event_receipts x where x.team_id=p_team and x.event_id=r.target_event_id;
   if target_receipt is not null then
    -- Share the existing event/closure creation lock. Later closure changes
    -- are an ordinary policy matter, not an unvalidated approval.
    perform pg_advisory_xact_lock(hashtextextended(p_team::text,37));
    perform 1 from public.team_locations l join sakura_external_provision_315.event_receipts x on x.team_id=l.team_id and x.location_id=l.id
    where x.request_id=target_receipt and l.is_active for share of l;
    if not found then raise exception 'Inactive target location' using errcode='42501'; end if;
   end if;
   perform sakura_external_provision_315.validate_scoped_makeup(p_team,r.athlete_id,r.source_event_id,r.target_event_id,r.requested_by);
   if target_receipt is not null then
    insert into sakura_external_provision_315.makeup_receipts values(r.id,target_receipt,p_team,r.athlete_id,r.source_event_id,r.target_event_id,auth.uid());
   end if;
  end if;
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
 where m.team_id=p_team and (m.user_id=a.user_id or exists(select 1 from public.parent_links l where l.team_id=p_team and l.athlete_id=r.athlete_id and l.parent_user_id=m.user_id))
 and (not scoped or sakura_external_provision_315.makeup_family(p_team,r.athlete_id,m.user_id));
 -- Earlier checks can predate a lock wait. Reject the whole transaction,
 -- including attendance and notification writes, if access was withdrawn.
 if not coalesce(public.is_team_coach(p_team),false) then
  raise exception 'Access denied';
 end if;
 if scoped and not sakura_external_provision_315.makeup_session(auth.uid()) then raise exception 'Access unavailable' using errcode='42501'; end if;
 return result_status;
end $function$
;
-- Private monotonic revision, including manager edits through existing APIs.
-- The actual beta team_events has no updated_at/version column.
create table sakura_external_provision_315.event_edit_versions(
 event_id uuid primary key references sakura_external_provision_315.event_receipts(event_id),
 revision bigint not null check(revision>0)
);
create table sakura_external_provision_315.event_edit_receipts(
 request_id uuid primary key, event_id uuid not null references sakura_external_provision_315.event_receipts(event_id),
 team_id uuid not null, grant_id uuid not null references sakura_external_provision_315.coach_receipts(request_id), actor_id uuid not null, expected_revision bigint not null,
 old_title text not null,old_start time,old_end time,old_notes text,old_cancelled boolean not null,
 title text not null,start_time time,end_time time,notes text,cancelled boolean not null,
 result_revision bigint not null, created_at timestamptz not null default clock_timestamp()
);
alter table sakura_external_provision_315.event_edit_versions enable row level security;
alter table sakura_external_provision_315.event_edit_receipts enable row level security;
revoke all on sakura_external_provision_315.event_edit_versions,sakura_external_provision_315.event_edit_receipts from public,anon,authenticated,service_role;

create function sakura_external_provision_315.event_has_pending_makeup(t uuid,e uuid)
returns boolean language sql volatile security invoker set search_path='' as $body$
 select exists(select from public.makeup_requests m where m.team_id=t and m.status='pending' and (m.source_event_id=e or m.target_event_id=e))
$body$;
revoke all on function sakura_external_provision_315.event_has_pending_makeup(uuid,uuid) from public,anon,authenticated,service_role;
create index scoped_event_edit_makeup_source_315 on public.makeup_requests(team_id,source_event_id) where status in ('pending','approved');
create index scoped_event_edit_makeup_target_315 on public.makeup_requests(team_id,target_event_id) where status in ('pending','approved');
-- Either practice can be cancelled after approval. A cancellation does
-- not rescind the approval or mutate attendance at either end. The existing
-- source/target locks serialize pending applications with cancellation.
create function sakura_external_provision_315.track_scoped_event_edit()
returns trigger language plpgsql security definer set search_path='' as $body$
begin
 if not exists(select from sakura_external_provision_315.event_receipts r where r.team_id=old.team_id and r.event_id=old.id) then return new; end if;
 if not old.cancelled and new.cancelled and
   (old.title,old.start_time,old.end_time,old.notes) is distinct from (new.title,new.start_time,new.end_time,new.notes)
 then raise exception 'Cancel without changing details' using errcode='22023'; end if;
 if old.cancelled and not new.cancelled then raise exception 'Cancelled practice cannot be reopened' using errcode='22023'; end if;
 if not old.cancelled and new.cancelled and sakura_external_provision_315.event_has_pending_makeup(old.team_id,old.id) then
  raise exception 'Resolve active makeup requests before cancellation' using errcode='22023'; end if;
 -- Pending applicants cannot yet see the other site's full event; silently
 -- changing its time would change the appointment they requested.
 if (old.start_time,old.end_time) is distinct from (new.start_time,new.end_time)
 and sakura_external_provision_315.event_has_pending_makeup(old.team_id,old.id) then
  raise exception 'Resolve pending makeup requests before changing time' using errcode='22023'; end if;
 if (old.title,old.start_time,old.end_time,old.notes,old.cancelled)
    is distinct from (new.title,new.start_time,new.end_time,new.notes,new.cancelled) then
  insert into sakura_external_provision_315.event_edit_versions as v values(old.id,1)
  on conflict(event_id) do update set revision=v.revision+1;
 end if;
 return new;
end $body$;
revoke all on function sakura_external_provision_315.track_scoped_event_edit() from public,anon,authenticated,service_role;
create trigger track_scoped_event_edit_315 before update on public.team_events for each row execute function sakura_external_provision_315.track_scoped_event_edit();

-- Detail is fetched only for an authorized current scoped coach/site. Legacy
-- events are not editable from this route. No raw audit/receipt rows exposed.
create function public.external_location_practice_edit_state_315(p_team uuid,p_event uuid,p_request uuid default null)
returns table(event_id uuid,location_id uuid,event_date date,title text,start_time time,end_time time,notes text,cancelled boolean,
 revision bigint,editable boolean,time_editable boolean,cancellable boolean,confirmed_request boolean)
language plpgsql stable security definer set search_path='' as $body$
declare v_manager boolean; v_sites uuid[];
begin
 select sc.is_manager,sc.sites into strict v_manager,v_sites from sakura_external_provision_315.read_scope(p_team) sc;
 if v_manager then raise exception 'Use manager calendar' using errcode='42501'; end if;
 return query select e.id,r.location_id,e.event_date,e.title,e.start_time,e.end_time,e.notes,e.cancelled,
  coalesce(v.revision,0), eligible.now_editable and not exists(select from public.team_events c where c.team_id=p_team and c.calendar_closure and not c.cancelled
  and (c.calendar_location_id is null or c.calendar_location_id=r.location_id) and e.event_date between c.event_date and coalesce(c.end_date,c.event_date)),
  eligible.now_editable and not sakura_external_provision_315.event_has_pending_makeup(p_team,p_event)
  and not exists(select from public.team_events c where c.team_id=p_team and c.calendar_closure and not c.cancelled
  and (c.calendar_location_id is null or c.calendar_location_id=r.location_id) and e.event_date between c.event_date and coalesce(c.end_date,c.event_date)),
  eligible.now_editable and not sakura_external_provision_315.event_has_pending_makeup(p_team,p_event),
  exists(select from sakura_external_provision_315.event_edit_receipts x where x.request_id=p_request and x.team_id=p_team and x.event_id=p_event
   and x.actor_id=auth.uid() and exists(select from sakura_external_provision_315.coach_receipts g where g.request_id=x.grant_id and g.revoked_at is null) and x.result_revision=coalesce(v.revision,0) and
   (x.title,x.start_time,x.end_time,x.notes,x.cancelled) is not distinct from (e.title,e.start_time,e.end_time,e.notes,e.cancelled))
 from sakura_external_provision_315.event_receipts r join public.team_events e on e.team_id=r.team_id and e.id=r.event_id
 join public.team_locations l on l.team_id=r.team_id and l.id=r.location_id and l.is_active
 left join sakura_external_provision_315.event_edit_versions v on v.event_id=e.id
 cross join lateral (select not e.cancelled and e.event_date>=(now() at time zone 'Asia/Tokyo')::date and e.event_type='practice'
 and e.attendance_required and not e.calendar_closure and e.calendar_location_id=r.location_id and e.event_date=r.practice_date
 and coalesce(e.end_date,e.event_date)=e.event_date and coalesce(to_jsonb(e)->>'joint_v1','false')='false'
 and to_jsonb(e)->>'series_120' is null as now_editable) eligible
 where r.team_id=p_team and r.event_id=p_event and r.location_id=any(v_sites);
end $body$;

create function public.external_location_update_practice_315(
 p_request uuid,p_team uuid,p_event uuid,p_expected_revision bigint,
 p_title text,p_start time,p_end time,p_notes text,p_cancel boolean
) returns bigint language plpgsql security definer set search_path='' as $body$
declare v_user uuid:=auth.uid(); v_manager boolean; v_sites uuid[]; v_grant uuid; v_rep uuid; v_site uuid;
 v_event public.team_events%rowtype; v_prev sakura_external_provision_315.event_edit_receipts%rowtype;
 v_title text:=btrim(p_title); v_notes text:=nullif(btrim(p_notes),''); v_revision bigint; v_result bigint;
begin
 if p_request is null or p_request='00000000-0000-0000-0000-000000000000'::uuid or p_team is null or p_event is null
  or p_expected_revision is null or p_expected_revision<0 or p_cancel is null
  or p_title is null or length(p_title)>120 or coalesce(length(p_notes),0)>2000 then raise exception 'Invalid edit' using errcode='22023'; end if;
 select sc.is_manager,sc.sites into strict v_manager,v_sites from sakura_external_provision_315.read_scope(p_team) sc;
 select r.location_id into v_site from sakura_external_provision_315.event_receipts r where r.team_id=p_team and r.event_id=p_event;
 if v_manager or v_site is null or not v_site=any(v_sites) then raise exception 'Access unavailable' using errcode='42501'; end if;
 select r.manager_id,r.request_id into v_rep,v_grant from sakura_external_provision_315.coach_receipts r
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
 perform 1 from public.team_locations l join sakura_external_provision_315.coach_location_scope s on s.location_id=l.id
 where l.team_id=p_team and l.id=v_site and l.is_active and s.request_id=v_grant for share of l,s;
 if not found then raise exception 'Access unavailable' using errcode='42501'; end if;
 perform pg_advisory_xact_lock(hashtextextended('external_practice_edit_315:'||p_request::text,0));
 select e.* into v_event from public.team_events e join sakura_external_provision_315.event_receipts r on r.team_id=e.team_id and r.event_id=e.id
 where e.team_id=p_team and e.id=p_event and e.event_type='practice' and e.attendance_required and not e.calendar_closure
 and e.calendar_location_id=v_site and e.event_date=r.practice_date and coalesce(e.end_date,e.event_date)=e.event_date
 and coalesce(to_jsonb(e)->>'joint_v1','false')='false' and to_jsonb(e)->>'series_120' is null for update of e;
 if not found then raise exception 'Access unavailable' using errcode='42501'; end if;
 select coalesce((select revision from sakura_external_provision_315.event_edit_versions where event_id=p_event),0) into v_revision;
 select sc.is_manager,sc.sites into strict v_manager,v_sites from sakura_external_provision_315.read_scope(p_team) sc;
 if v_manager or not v_site=any(v_sites) or not sakura_external_provision_315.makeup_session(v_user) then raise exception 'Access unavailable' using errcode='42501'; end if;
 -- Cancellation may preserve nullable legacy fields but may not edit the
 -- schedule text/times in the same operation. A separate edit is explicit.
 if p_cancel then v_title:=p_title; v_notes:=p_notes;
 elsif length(v_title) not between 1 and 120 or p_start is null or p_end is null or p_start>=p_end then
  raise exception 'Invalid practice' using errcode='22023'; end if;
 select * into v_prev from sakura_external_provision_315.event_edit_receipts r where r.request_id=p_request;
 if found then
  if v_prev.grant_id is distinct from v_grant or (v_prev.team_id,v_prev.event_id,v_prev.actor_id,v_prev.expected_revision,v_prev.title,v_prev.start_time,v_prev.end_time,v_prev.notes,v_prev.cancelled)
  is distinct from (p_team,p_event,v_user,p_expected_revision,v_title,p_start,p_end,v_notes,p_cancel)
  or v_prev.result_revision<>v_revision or
  (v_event.title,v_event.start_time,v_event.end_time,v_event.notes,v_event.cancelled) is distinct from (v_title,p_start,p_end,v_notes,p_cancel)
  then raise exception 'Practice edit request conflict or changed' using errcode='PT409'; end if;
  return v_revision;
 end if;
 if v_revision<>p_expected_revision then raise exception 'Practice changed; reload' using errcode='PT409'; end if;
 if v_event.cancelled or v_event.event_date<(now() at time zone 'Asia/Tokyo')::date then raise exception 'Practice is not editable' using errcode='22023'; end if;
 if p_cancel then
  if (v_event.title,v_event.start_time,v_event.end_time,v_event.notes) is distinct from (v_title,p_start,p_end,v_notes) then raise exception 'Cancel without changing details' using errcode='22023'; end if;
  if sakura_external_provision_315.event_has_pending_makeup(p_team,p_event) then raise exception 'Resolve active makeup requests before cancellation' using errcode='22023'; end if;
 else
  perform pg_advisory_xact_lock(hashtextextended(p_team::text,37));
  if exists(select from public.team_events c where c.team_id=p_team and c.calendar_closure and not c.cancelled
   and (c.calendar_location_id is null or c.calendar_location_id=v_site) and v_event.event_date between c.event_date and coalesce(c.end_date,c.event_date))
   then raise exception 'Practice day is closed' using errcode='22023'; end if;
 end if;
 if (v_event.title,v_event.start_time,v_event.end_time,v_event.notes,v_event.cancelled) is distinct from (v_title,p_start,p_end,v_notes,p_cancel) then
  update public.team_events set title=v_title,start_time=p_start,end_time=p_end,notes=v_notes,cancelled=p_cancel where team_id=p_team and id=p_event;
 end if;
 select coalesce((select revision from sakura_external_provision_315.event_edit_versions where event_id=p_event),0) into v_result;
 insert into sakura_external_provision_315.event_edit_receipts(request_id,event_id,team_id,grant_id,actor_id,expected_revision,old_title,old_start,old_end,old_notes,old_cancelled,title,start_time,end_time,notes,cancelled,result_revision)
 values(p_request,p_event,p_team,v_grant,v_user,p_expected_revision,v_event.title,v_event.start_time,v_event.end_time,v_event.notes,v_event.cancelled,v_title,p_start,p_end,v_notes,p_cancel,v_result);
 return v_result;
end $body$;
revoke all on function public.external_location_practice_edit_state_315(uuid,uuid,uuid),public.external_location_update_practice_315(uuid,uuid,uuid,bigint,text,time,time,text,boolean) from public,anon,authenticated,service_role;
grant execute on function public.external_location_practice_edit_state_315(uuid,uuid,uuid),public.external_location_update_practice_315(uuid,uuid,uuid,bigint,text,time,time,text,boolean) to authenticated;
commit;
