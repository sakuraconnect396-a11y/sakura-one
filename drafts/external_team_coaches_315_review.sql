-- Review-only addition to external_team_provision_315_review.sql.
-- Not a live migration. No public endpoint, no implicit full coach access.
begin;
do $guard$
begin
  if current_setting('sakura.isolated_external_team_test', true) is distinct from 'yes'
     or current_user <> 'postgres'
     or to_regprocedure('public.create_team(text)') is not null
     or to_regclass('sakura_external_provision_315.receipts') is null then
    raise exception 'Isolated external-team review only';
  end if;
end
$guard$;
create table sakura_external_provision_315.coach_receipts (
  request_id uuid primary key,
  team_id uuid not null,
  manager_id uuid not null,
  coach_id uuid not null,
  access_kind text not null check(access_kind in ('full_coach','feedback_staff','location_coach')),
  membership_created_at timestamptz,
  created_at timestamptz not null default now(),
  revoked_at timestamptz,
  check(manager_id<>coach_id),
  check((access_kind='full_coach')=(membership_created_at is not null))
);
create unique index one_active_coach_315 on sakura_external_provision_315.coach_receipts(team_id,coach_id) where revoked_at is null;
alter table sakura_external_provision_315.coach_receipts enable row level security;
revoke all on sakura_external_provision_315.coach_receipts from public,anon,authenticated,service_role;

-- Only the independently verified initial manager can approve an assignment;
-- the database operator performs the action after that approval. It is not a
-- claim about the caller's browser session or a way for coaches to self-promote.
create function sakura_external_provision_315.lock_manager(
 p_team uuid, p_manager uuid, p_coach uuid
) returns void language plpgsql security invoker set search_path=''
as $body$
begin
 if current_user <> 'postgres' or p_team is null or p_manager is null or p_coach is null
    or p_manager=p_coach then raise exception 'Operator and distinct manager/coach required' using errcode='42501'; end if;
 perform 1 from sakura_external_provision_315.receipts r
 join public.team_members m on m.team_id=r.team_id and m.user_id=r.manager_id and m.role='coach'
 join auth.users u on u.id=r.manager_id
 where r.team_id=p_team and r.manager_id=p_manager
 and u.email_confirmed_at is not null and u.email is not null and not u.is_anonymous
 and u.deleted_at is null and (u.banned_until is null or u.banned_until<=pg_catalog.clock_timestamp())
 for share of r,m,u;
 if not found then raise exception 'Active initial manager approval required' using errcode='42501'; end if;
 perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('external_coach_315:'||p_team::text||':'||p_coach::text,0));
end
$body$;
revoke all on function sakura_external_provision_315.lock_manager(uuid,uuid,uuid)
 from public,anon,authenticated,service_role;

create function sakura_external_provision_315.assign_coach(
 p_request uuid, p_team uuid, p_manager uuid, p_coach uuid, p_access text
) returns uuid language plpgsql security invoker set search_path=''
as $body$
declare v_prev sakura_external_provision_315.coach_receipts%rowtype;
 v_created timestamptz;
begin
 if p_request is null or p_request='00000000-0000-0000-0000-000000000000'::uuid
    or p_access is null or p_access not in ('full_coach','feedback_staff') then
   raise exception 'Explicit access selection required' using errcode='22023';
 end if;
 perform sakura_external_provision_315.lock_manager(p_team,p_manager,p_coach);
 perform 1 from auth.users u where u.id=p_coach and u.email is not null and u.email_confirmed_at is not null
   and not u.is_anonymous and u.deleted_at is null
   and (u.banned_until is null or u.banned_until<=pg_catalog.clock_timestamp()) for share;
 if not found then raise exception 'Verified active coach account required' using errcode='42501'; end if;
 select * into v_prev from sakura_external_provision_315.coach_receipts where request_id=p_request for update;
 if found then
   if v_prev.team_id is distinct from p_team or v_prev.manager_id is distinct from p_manager or
      v_prev.coach_id is distinct from p_coach or v_prev.access_kind is distinct from p_access or v_prev.revoked_at is not null then
     raise exception 'Assignment conflicts or revoked' using errcode='PT409';
   end if;
   if p_access='full_coach' then
     perform 1 from public.team_members where team_id=p_team and user_id=p_coach
       and role='coach' and created_at=v_prev.membership_created_at for share;
   else
     perform 1 from public.staff_permissions_040 where team_id=p_team and user_id=p_coach and role='coach'
       and not dashboard_read and feedback_read and feedback_create and not feedback_edit for share;
   end if;
   if not found then raise exception 'Assignment no longer matches receipt' using errcode='PT409'; end if;
   return p_coach;
 end if;

 -- No adopting or replacing existing roles, no broadening an existing staff row,
 -- or automatic restoration after revocation; reassignment needs a reviewed flow.
 if exists(select from sakura_external_provision_315.coach_receipts where team_id=p_team and coach_id=p_coach)
 or exists(select from public.team_members where team_id=p_team and user_id=p_coach)
 or exists(select from public.staff_permissions_040 where team_id=p_team and user_id=p_coach) then
   raise exception 'An independent assignment already exists' using errcode='PT409';
 end if;
 if p_access='full_coach' then
   -- Existing legacy coach role includes fee/roster/invite management. Select it
   -- only for a manager-approved full-rights coach. No implicit privilege grant.
   insert into public.team_members(team_id,user_id,role) values(p_team,p_coach,'coach')
     returning created_at into v_created;
 else
   -- Mirror the existing feedback staff restriction: a player/guardian account
   -- cannot be delegated staff access absent same-team coach membership.
   if exists(select from public.team_members where user_id=p_coach and role in ('athlete','parent')) then
     raise exception 'Existing athlete or parent cannot be a limited staff account' using errcode='42501';
   end if;
   insert into public.staff_permissions_040(team_id,user_id,role,dashboard_read,feedback_read,feedback_create,feedback_edit)
     values(p_team,p_coach,'coach',false,true,true,false);
 end if;
 insert into sakura_external_provision_315.coach_receipts(request_id,team_id,manager_id,coach_id,access_kind,membership_created_at)
   values(p_request,p_team,p_manager,p_coach,p_access,v_created);
 return p_coach;
end
$body$;
revoke all on function sakura_external_provision_315.assign_coach(uuid,uuid,uuid,uuid,text)
 from public,anon,authenticated,service_role;

create function sakura_external_provision_315.revoke_coach(
 p_request uuid,p_team uuid,p_manager uuid,p_coach uuid
) returns boolean language plpgsql security invoker set search_path=''
as $body$
declare v_prev sakura_external_provision_315.coach_receipts%rowtype;
begin
 perform sakura_external_provision_315.lock_manager(p_team,p_manager,p_coach);
 select * into v_prev from sakura_external_provision_315.coach_receipts where request_id=p_request for update;
 if not found or v_prev.team_id is distinct from p_team or v_prev.manager_id is distinct from p_manager
  or v_prev.coach_id is distinct from p_coach then
    raise exception 'Assignment receipt required' using errcode='42501';
 end if;
 if v_prev.revoked_at is not null then return true; end if;
 if v_prev.access_kind='full_coach' then
   -- Refuse to delete a new/replaced role created outside the audited grant.
   if exists(select from public.team_members where team_id=p_team and user_id=p_coach and role='coach') then
     delete from public.team_members where team_id=p_team and user_id=p_coach and role='coach'
       and created_at=v_prev.membership_created_at;
     if not found then raise exception 'Coach membership changed' using errcode='PT409'; end if;
   end if;
 elsif v_prev.access_kind='feedback_staff' then
   if exists(select from public.staff_permissions_040 where team_id=p_team and user_id=p_coach) then
     delete from public.staff_permissions_040 where team_id=p_team and user_id=p_coach and role='coach'
       and not dashboard_read and feedback_read and feedback_create and not feedback_edit;
     if not found then raise exception 'Staff permission changed' using errcode='PT409'; end if;
   end if;
 end if;
 update sakura_external_provision_315.coach_receipts set revoked_at=pg_catalog.clock_timestamp() where request_id=p_request;
 return true;
end
$body$;
revoke all on function sakura_external_provision_315.revoke_coach(uuid,uuid,uuid,uuid)
 from public,anon,authenticated,service_role;
commit;
