-- Review-only compatibility for approved makeup at a scoped practice.
begin;
do $guard$ begin
 if current_setting('sakura.isolated_external_team_test',true) is distinct from 'yes' or current_user<>'postgres'
 or to_regprocedure('sakura_external_provision_315.event_member_allowed(uuid,uuid,uuid)') is null
 or to_regprocedure('public.create_team(text)') is not null then raise exception 'Isolated external-team review only'; end if;
 if (select md5(prosrc) from pg_proc where oid=to_regprocedure('sakura_private.submit_makeup(uuid,uuid,uuid,uuid)')) is distinct from '4d9061ddfb30f76352a903447647bc45'
 or (select md5(prosrc) from pg_proc where oid=to_regprocedure('sakura_private.decide_makeup(uuid,uuid,boolean)')) is distinct from 'b22ebdf40dd0db80aee9f4c299940893'
 or (select md5(prosrc) from pg_proc where oid=to_regprocedure('sakura_private.check_makeup_events(uuid,uuid,uuid,uuid)')) is distinct from '6d259025f343427fe0534e682265121b'
 or (select md5(prosrc) from pg_proc where oid=to_regprocedure('sakura_private.off_day_roster_111(uuid,uuid,uuid)')) is distinct from '059ac38da4204809c327c9b6d6e519c6'
 or (select md5(prosrc) from pg_proc where oid=to_regprocedure('sakura_private.check_practice_class_v1()')) is distinct from '938c65a41868a885e9f06930a8fbd588'
 then raise exception 'Makeup workflow drift; review merged definitions'; end if;
 if exists(select from pg_proc where oid in ('sakura_private.submit_makeup(uuid,uuid,uuid,uuid)'::regprocedure,'sakura_private.decide_makeup(uuid,uuid,boolean)'::regprocedure)
  and (pg_get_userbyid(proowner)<>'postgres' or not has_function_privilege('authenticated',oid,'EXECUTE') or has_function_privilege('anon',oid,'EXECUTE') or has_function_privilege('service_role',oid,'EXECUTE'))) then
  raise exception 'Makeup ACL drift'; end if;
end $guard$;
-- Immutable original targets are unchanged; a distinct private authorization
-- records the specific request approved by a current full coach.
create table sakura_external_provision_315.makeup_receipts(
 request_id uuid primary key references public.makeup_requests(id),
 event_request_id uuid not null references sakura_external_provision_315.event_receipts(request_id),
 team_id uuid not null,athlete_id uuid not null,source_event_id uuid not null, target_event_id uuid not null,actor_id uuid not null,
 unique(team_id,target_event_id,athlete_id)
);
alter table sakura_external_provision_315.makeup_receipts enable row level security;
revoke all on sakura_external_provision_315.makeup_receipts from public,anon,authenticated,service_role;
create function sakura_external_provision_315.scoped_makeup_touches(t uuid,s uuid,d uuid)
returns boolean language sql stable security invoker set search_path='' as $body$
 select exists(select from sakura_external_provision_315.event_receipts r where r.team_id=t and r.event_id in (s,d))
$body$;
create function sakura_external_provision_315.makeup_family(t uuid,a uuid,u uuid)
returns boolean language sql stable security invoker set search_path='' as $body$
 select exists(select from public.athletes x join public.team_members m on m.team_id=x.team_id and m.user_id=u
 join auth.users au on au.id=u
 where x.team_id=t and x.id=a and x.status='active'
 and au.email is not null and au.email_confirmed_at is not null and not au.is_anonymous and au.deleted_at is null
 and (au.banned_until is null or au.banned_until<=statement_timestamp())
 and ((m.role='athlete' and x.user_id=u) or (m.role='parent' and exists(select from public.parent_links p where p.team_id=t and p.athlete_id=a and p.parent_user_id=u))))
$body$;
create function sakura_external_provision_315.makeup_session(u uuid)
returns boolean language sql stable security invoker set search_path='' as $body$
 select exists(select from auth.users au join auth.sessions s on s.user_id=au.id
 where au.id=u and s.id::text=auth.jwt()->>'session_id' and coalesce(auth.jwt()->>'is_anonymous','false')='false'
 and (s.not_after is null or s.not_after>clock_timestamp()) and au.email is not null and au.email_confirmed_at is not null
 and not au.is_anonymous and au.deleted_at is null and (au.banned_until is null or au.banned_until<=statement_timestamp()))
$body$;
-- At approval, source/target locks are already held by the legacy workflow.
-- At request submission this is a validation only; approval always rechecks.
create function sakura_external_provision_315.validate_scoped_makeup(t uuid,a uuid,s uuid,d uuid,requester uuid)
returns void language plpgsql security invoker set search_path='' as $body$
declare source_receipt uuid; target_site uuid;
begin
 if not sakura_external_provision_315.makeup_family(t,a,requester) then raise exception 'Access unavailable' using errcode='42501'; end if;
 select r.request_id into source_receipt from sakura_external_provision_315.event_receipts r where r.team_id=t and r.event_id=s;
 -- An original registered practice remains a source. Do not chain a makeup
 -- guest into another source until the team's repeat-makeup rule is defined.
 if source_receipt is not null and not exists(select from sakura_external_provision_315.event_targets x where x.request_id=source_receipt and x.athlete_id=a) then
  raise exception 'Original practice absence required' using errcode='22023'; end if;
 if exists(select from public.team_events e where e.team_id=t and e.id in (s,d) and (e.calendar_closure or coalesce(to_jsonb(e)->>'joint_v1','false')<>'false')) then
  raise exception 'Ordinary practice required' using errcode='22023'; end if;
 select r.location_id into target_site from sakura_external_provision_315.event_receipts r where r.team_id=t and r.event_id=d;
 if target_site is not null then
  if not exists(select from public.team_events e join public.team_locations l on l.team_id=e.team_id and l.id=e.calendar_location_id and l.is_active
   where e.team_id=t and e.id=d and l.id=target_site and e.event_type='practice' and e.attendance_required and not e.cancelled
   and e.event_date>=(now() at time zone 'Asia/Tokyo')::date and (l.practice_days&(1<<extract(dow from e.event_date)::int))<>0
   and not exists(select from public.team_events c where c.team_id=t and c.calendar_closure and not c.cancelled
    and (c.calendar_location_id is null or c.calendar_location_id=l.id) and e.event_date between c.event_date and coalesce(c.end_date,c.event_date))) then
   raise exception 'Invalid scoped target' using errcode='22023'; end if;
  if exists(select from public.event_attendance x where x.team_id=t and x.event_id=d and x.athlete_id=a) then raise exception 'Already assigned to target' using errcode='22023'; end if;
 end if;
end $body$;
-- Guest visibility depends on current active role/link, matching receipt AND
-- approved request and existing response. Pending requests do not reveal events.
create function sakura_external_provision_315.approved_guest(t uuid,e uuid,a uuid)
returns boolean language sql stable security invoker set search_path='' as $body$
 select exists(select from sakura_external_provision_315.makeup_receipts x
 join sakura_external_provision_315.event_receipts r
 on r.request_id=x.event_request_id and r.team_id=x.team_id and r.event_id=x.target_event_id
 join public.makeup_requests m on m.id=x.request_id and m.team_id=x.team_id and m.athlete_id=x.athlete_id
 and m.source_event_id=x.source_event_id and m.target_event_id=x.target_event_id and m.status='approved' and m.decided_by=x.actor_id
 join public.athletes aa on aa.team_id=x.team_id and aa.id=x.athlete_id and aa.status='active'
 join public.team_locations l on l.team_id=r.team_id and l.id=r.location_id and l.is_active
 where x.team_id=t and x.target_event_id=e and x.athlete_id=a)
$body$;
-- Lock current identity, membership and family link during scoped approval.
-- No role is granted. The existing athlete and event locks remain in place.
create function sakura_external_provision_315.lock_makeup_actor(t uuid,a uuid,requester uuid,approver uuid)
returns void language plpgsql security invoker set search_path='' as $body$
begin
 if not sakura_external_provision_315.makeup_session(approver) then raise exception 'Access unavailable' using errcode='42501'; end if;
 perform 1 from auth.users u join auth.sessions s on s.user_id=u.id
 where u.id=approver and s.id::text=auth.jwt()->>'session_id' and (s.not_after is null or s.not_after>clock_timestamp())
 for share of u,s;
 if not found then raise exception 'Access unavailable' using errcode='42501'; end if;
 perform 1 from public.team_members m where m.team_id=t and m.user_id=approver and m.role='coach' for share;
 if not found then raise exception 'Access unavailable' using errcode='42501'; end if;
 if requester is not null then
  perform 1 from public.team_members m join auth.users u on u.id=m.user_id
  where m.team_id=t and m.user_id=requester and m.role in ('athlete','parent') for share of m,u;
  if not found then raise exception 'Access unavailable' using errcode='42501'; end if;
  perform 1 from public.parent_links p where p.team_id=t and p.athlete_id=a and p.parent_user_id=requester for share;
  if not sakura_external_provision_315.makeup_family(t,a,requester) then raise exception 'Access unavailable' using errcode='42501'; end if;
 end if;
end $body$;
revoke all on function sakura_external_provision_315.scoped_makeup_touches(uuid,uuid,uuid),sakura_external_provision_315.makeup_family(uuid,uuid,uuid),sakura_external_provision_315.makeup_session(uuid),sakura_external_provision_315.validate_scoped_makeup(uuid,uuid,uuid,uuid,uuid),sakura_external_provision_315.approved_guest(uuid,uuid,uuid),sakura_external_provision_315.lock_makeup_actor(uuid,uuid,uuid,uuid) from public,anon,authenticated,service_role;
create or replace function sakura_external_provision_315.event_member_allowed(p_team uuid,p_event uuid,p_user uuid)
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
 where p.team_id=a.team_id and p.athlete_id=a.id and p.parent_user_id=m.user_id))))
 or exists(select from sakura_external_provision_315.makeup_receipts x
 join public.event_attendance att on att.team_id=x.team_id and att.event_id=x.target_event_id and att.athlete_id=x.athlete_id
 where x.team_id=p_team and x.target_event_id=p_event
 and sakura_external_provision_315.approved_guest(x.team_id,x.target_event_id,x.athlete_id)
 and sakura_external_provision_315.makeup_family(x.team_id,x.athlete_id,p_user))))
$body$;

create or replace function sakura_external_provision_315.guard_scoped_event_response() returns trigger
language plpgsql security definer set search_path='' as $body$
begin
 if tg_op<>'DELETE' and exists(select from sakura_external_provision_315.event_receipts r where r.team_id=new.team_id and r.event_id=new.event_id) then
  perform 1 from public.team_events e where e.team_id=new.team_id and e.id=new.event_id and not e.cancelled for share;
  if not found then raise exception 'Cancelled practice attendance is frozen' using errcode='42501'; end if;
 end if;
 if tg_op='DELETE' then
  if exists(select from sakura_external_provision_315.event_receipts r where r.team_id=old.team_id and r.event_id=old.event_id) then
   raise exception 'Scoped response must not be deleted' using errcode='42501'; end if;
  return old;
 end if;
 if exists(select from sakura_external_provision_315.event_receipts r where r.team_id=new.team_id and r.event_id=new.event_id)
 and not exists(select from sakura_external_provision_315.event_receipts r
 join sakura_external_provision_315.event_targets t on t.request_id=r.request_id
 where r.team_id=new.team_id and r.event_id=new.event_id and t.athlete_id=new.athlete_id)
 and not (tg_op='UPDATE' and sakura_external_provision_315.approved_guest(new.team_id,new.event_id,new.athlete_id))
 and not coalesce((tg_op='INSERT' and new.status='attending' and new.reason is null and new.related_event_id is null and new.updated_by=auth.uid()
  and public.is_team_coach(new.team_id) and sakura_external_provision_315.makeup_session(auth.uid())
  and exists(select from sakura_external_provision_315.makeup_receipts x join public.makeup_requests m on m.id=x.request_id
   where x.team_id=new.team_id and x.target_event_id=new.event_id and x.athlete_id=new.athlete_id and x.actor_id=auth.uid()
    and m.team_id=x.team_id and m.athlete_id=x.athlete_id and m.source_event_id=x.source_event_id and m.target_event_id=x.target_event_id and m.status='pending')),false) then
  raise exception 'Scoped event target cannot be broadened' using errcode='42501'; end if;
 if tg_op='UPDATE' and exists(select from sakura_external_provision_315.event_receipts r where r.team_id=old.team_id and r.event_id=old.event_id)
 and (old.team_id,old.event_id,old.athlete_id) is distinct from (new.team_id,new.event_id,new.athlete_id) then
  raise exception 'Scoped response identity is immutable' using errcode='42501'; end if;
 return new;
end $body$;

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
create or replace function public.external_location_responses_315(p_team uuid,p_event uuid)
returns table(athlete_id uuid,athlete_name text,response_status text,reason text,related_event_id uuid,
 related_event_restricted boolean,updated_at timestamptz,editable boolean)
language plpgsql stable security definer set search_path='' as $body$
declare v_manager boolean; v_sites uuid[]; v_site uuid; v_editable_event boolean;
begin
 select sc.is_manager,sc.sites into strict v_manager,v_sites from sakura_external_provision_315.read_scope(p_team) sc;
 select e.calendar_location_id,
  coalesce(not v_manager and e.event_type='practice' and not e.cancelled and not e.calendar_closure
   and e.attendance_required and e.event_date>=(now() at time zone 'Asia/Tokyo')::date,false)
 into v_site,v_editable_event from public.team_events e
 where e.team_id=p_team and e.id=p_event and (v_manager or (e.calendar_location_id=any(v_sites)
 and coalesce(to_jsonb(e)->>'joint_v1','false')='false'));
 if not found then raise exception 'Access unavailable' using errcode='42501'; end if;
 return query select a.id,a.name,r.status,
 case when hidden.value then null else r.reason end,
 case when hidden.value then null else r.related_event_id end,
 hidden.value,r.updated_at,
 -- This is only an advisory capability. The write RPC independently locks,
 -- rechecks session/assignment/athlete/event/makeup and compares the old row.
 coalesce(v_editable_event and a.status='active' and r.related_event_id is null
 and not exists(select from public.makeup_requests m where m.team_id=r.team_id and m.athlete_id=r.athlete_id
  and r.event_id in (m.source_event_id,m.target_event_id) and m.status in ('pending','approved')),false)
 from public.event_attendance r join public.athletes a on a.team_id=r.team_id and a.id=r.athlete_id
 left join public.team_events rel on rel.team_id=r.team_id and rel.id=r.related_event_id
 cross join lateral (select (not v_manager and
 ((sakura_external_provision_315.approved_guest(r.team_id,r.event_id,r.athlete_id) and not exists(select from public.athlete_locations al where al.team_id=a.team_id and al.athlete_id=a.id and al.location_id=v_site))
 or (r.related_event_id is not null and not coalesce(
 rel.calendar_location_id=any(v_sites) and coalesce(to_jsonb(rel)->>'joint_v1','false')='false',false)))) value) hidden
 where r.team_id=p_team and r.event_id=p_event and (v_manager or exists(select from public.athlete_locations al
  where al.team_id=a.team_id and al.athlete_id=a.id and al.location_id=v_site) or sakura_external_provision_315.approved_guest(r.team_id,r.event_id,r.athlete_id))
 order by a.id;
end $body$;


-- Request/result visibility for new scoped workflow only. Keep legacy policy.
create function sakura_external_provision_315.scoped_makeup_read_allowed(t uuid,a uuid,s uuid,d uuid)
returns boolean language sql stable security definer set search_path='' as $body$
 select not sakura_external_provision_315.scoped_makeup_touches(t,s,d)
 or (sakura_external_provision_315.makeup_session(auth.uid()) and
   (public.is_team_coach(t) or sakura_external_provision_315.makeup_family(t,a,auth.uid())))
$body$;
revoke all on function sakura_external_provision_315.scoped_makeup_read_allowed(uuid,uuid,uuid,uuid) from public,anon,authenticated,service_role;
grant execute on function sakura_external_provision_315.scoped_makeup_read_allowed(uuid,uuid,uuid,uuid) to authenticated;
create policy scoped_makeup_read_315 on public.makeup_requests as restrictive for select to authenticated
 using(sakura_external_provision_315.scoped_makeup_read_allowed(team_id,athlete_id,source_event_id,target_event_id));
-- Only scoped makeup notification titles/IDs; existing notices are unchanged.
create function sakura_external_provision_315.scoped_makeup_notice_allowed(t uuid,ref uuid)
returns boolean language sql stable security definer set search_path='' as $body$
 select not exists(select from public.makeup_requests r where r.team_id=t and r.id=ref
 and sakura_external_provision_315.scoped_makeup_touches(t,r.source_event_id,r.target_event_id)
 and not sakura_external_provision_315.scoped_makeup_read_allowed(t,r.athlete_id,r.source_event_id,r.target_event_id))
$body$;
revoke all on function sakura_external_provision_315.scoped_makeup_notice_allowed(uuid,uuid) from public,anon,authenticated,service_role;
grant execute on function sakura_external_provision_315.scoped_makeup_notice_allowed(uuid,uuid) to authenticated;
create policy scoped_makeup_notice_315 on public.notifications as restrictive for select to authenticated
 using(notification_type is distinct from 'attendance' or title not in ('振替希望の連絡','振替申請が承認されました','振替申請が否認されました') or reference_id is null
 or sakura_external_provision_315.scoped_makeup_notice_allowed(team_id,reference_id));

-- A candidate search is narrower than calendar visibility: confirmed own
-- absence, one requested athlete/team, bounded dates, only selectable scoped
-- ordinary practice summaries. No private notes, roster or other athletes.
create function public.external_scoped_makeup_candidates_315(p_team uuid,p_athlete uuid,p_source uuid,p_first date,p_last date)
returns table(id uuid,title text,event_date date,location text,start_time time,event_type text)
language plpgsql stable security definer set search_path='' as $body$
begin
 if not sakura_external_provision_315.makeup_session(auth.uid())
 or not sakura_external_provision_315.makeup_family(p_team,p_athlete,auth.uid()) then
  raise exception 'Access unavailable' using errcode='42501'; end if;
 perform sakura_external_provision_315.validate_calendar_window(p_first,p_last);
 if not exists(select from public.event_attendance a join public.team_events e on e.team_id=a.team_id and e.id=a.event_id
  where a.team_id=p_team and a.athlete_id=p_athlete and a.event_id=p_source and a.status='absent'
  and e.event_type='practice' and e.attendance_required and not e.cancelled and not e.calendar_closure
  and coalesce(to_jsonb(e)->>'joint_v1','false')='false')
 or exists(select from public.makeup_requests m where m.team_id=p_team and m.athlete_id=p_athlete and m.source_event_id=p_source and m.status in ('pending','approved'))
 or exists(select from sakura_external_provision_315.event_receipts r where r.team_id=p_team and r.event_id=p_source
  and not exists(select from sakura_external_provision_315.event_targets x where x.request_id=r.request_id and x.athlete_id=p_athlete))
 then return; end if;
 return query select e.id,'練習'::text,e.event_date,l.name,e.start_time,e.event_type from public.team_events e
 join sakura_external_provision_315.event_receipts r on r.team_id=e.team_id and r.event_id=e.id
 join public.team_locations l on l.team_id=e.team_id and l.id=e.calendar_location_id and l.id=r.location_id and l.is_active
 where e.team_id=p_team and e.id<>p_source and e.event_type='practice' and not e.calendar_closure and not e.cancelled and e.attendance_required
 and coalesce(to_jsonb(e)->>'joint_v1','false')='false'
 and e.event_date between greatest(p_first,(now() at time zone 'Asia/Tokyo')::date) and p_last
 and (l.practice_days&(1<<extract(dow from e.event_date)::int))<>0
 and not exists(select from public.event_attendance a where a.team_id=p_team and a.event_id=e.id and a.athlete_id=p_athlete)
 and not exists(select from public.makeup_requests m where m.team_id=p_team and m.athlete_id=p_athlete and m.target_event_id=e.id and m.status in ('pending','approved'))
 and not exists(select from public.team_events c where c.team_id=p_team and c.calendar_closure and not c.cancelled
  and (c.calendar_location_id is null or c.calendar_location_id=l.id) and e.event_date between c.event_date and coalesce(c.end_date,c.event_date))
 order by e.event_date,e.start_time,e.id;
end $body$;
revoke all on function public.external_scoped_makeup_candidates_315(uuid,uuid,uuid,date,date) from public,anon,authenticated,service_role;
grant execute on function public.external_scoped_makeup_candidates_315(uuid,uuid,uuid,date,date) to authenticated;
commit;
