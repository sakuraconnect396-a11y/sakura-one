-- Review-only: separate, email-bound scoped coach invitation. No mail sending,
-- no changes to existing athlete/guardian invitations or legacy membership.
begin;
do $guard$ begin
 if current_setting('sakura.isolated_external_team_test',true) is distinct from 'yes'
 or current_user<>'postgres' or to_regprocedure('public.create_team(text)') is not null
 or to_regprocedure('sakura_external_provision_315.assign_location_coach(uuid,uuid,uuid,uuid,uuid[])') is null
 or to_regprocedure('public.external_manager_change_locations_315(uuid,uuid,uuid,bigint,uuid[])') is null
 then raise exception 'Isolated external-team review only'; end if;
end $guard$;
create table sakura_external_provision_315.coach_invites(
 request_id uuid primary key, team_id uuid not null, manager_id uuid not null,
 intended_email text not null, token_hash bytea not null unique check(octet_length(token_hash)=32),
 location_ids uuid[] not null check(cardinality(location_ids)>0 and array_position(location_ids,null) is null),
 created_at timestamptz not null default clock_timestamp(), expires_at timestamptz not null,
 accepted_at timestamptz, accepted_by uuid, revoked_at timestamptz,
 check(expires_at>created_at),check((accepted_at is null)=(accepted_by is null)),
 check(accepted_at is null or revoked_at is null)
);
create index coach_invite_pending_team_email on sakura_external_provision_315.coach_invites(team_id,intended_email)
 where accepted_at is null and revoked_at is null;
alter table sakura_external_provision_315.coach_invites enable row level security;
revoke all on sakura_external_provision_315.coach_invites from public,anon,authenticated,service_role;

-- Locks the authoritative initial manager role and current login session.
-- No lookup of recipient accounts at issuance.
create function sakura_external_provision_315.lock_invite_manager(p_team uuid)
returns uuid language plpgsql security invoker set search_path='' as $body$
declare v_user uuid:=auth.uid();
begin
 if v_user is null or coalesce(auth.jwt()->>'is_anonymous','false')<>'false' then
 raise exception 'Manager access required' using errcode='42501'; end if;
 perform 1 from sakura_external_provision_315.receipts r
 join public.team_members m on m.team_id=r.team_id and m.user_id=r.manager_id and m.role='coach'
 join auth.users u on u.id=r.manager_id
 where r.team_id=p_team and r.manager_id=v_user and u.email_confirmed_at is not null
 and u.email is not null and not u.is_anonymous and u.deleted_at is null
 and (u.banned_until is null or u.banned_until<=clock_timestamp()) for share of r,m,u;
 if not found then raise exception 'Manager access required' using errcode='42501'; end if;
 perform 1 from auth.sessions s where s.user_id=v_user and s.id::text=auth.jwt()->>'session_id'
 and (s.not_after is null or s.not_after>clock_timestamp()) for share;
 if not found then raise exception 'Manager access required' using errcode='42501'; end if;
 return v_user;
end $body$;
revoke all on function sakura_external_provision_315.lock_invite_manager(uuid) from public,anon,authenticated,service_role;

create function public.external_manager_issue_coach_invite_315(p_request uuid,p_team uuid,p_email text,p_locations uuid[],p_token uuid)
returns uuid language plpgsql security definer set search_path='' as $body$
declare v_manager uuid; v_email text:=lower(btrim(p_email)); v_sites uuid[]; v_n int;
 v_hash bytea; v_prev sakura_external_provision_315.coach_invites%rowtype; v_now timestamptz;
begin
 v_manager:=sakura_external_provision_315.lock_invite_manager(p_team);
 if p_request is null or p_request='00000000-0000-0000-0000-000000000000'::uuid
 or p_token is null or p_token::text!~'^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$'
 or p_request=p_token or v_email is null or length(v_email)>254
 or v_email!~'^[^[:space:]@]+@[^[:space:]@]+\.[^[:space:]@]+$'
 or p_locations is null or cardinality(p_locations)=0 or array_position(p_locations,null) is not null
 then raise exception 'Explicit email, random token and locations required' using errcode='22023'; end if;
 select array_agg(distinct x order by x) into v_sites from unnest(p_locations) x;
 if cardinality(v_sites)<>cardinality(p_locations) then raise exception 'Duplicate location' using errcode='22023'; end if;
 v_hash:=sha256(convert_to(p_token::text,'UTF8'));
 perform pg_advisory_xact_lock(hashtextextended('external_invite_email_315:'||p_team::text||':'||v_email,0));
 select * into v_prev from sakura_external_provision_315.coach_invites i where i.request_id=p_request for update;
 v_now:=clock_timestamp();
 if found then
  if (v_prev.team_id,v_prev.manager_id,v_prev.intended_email,v_prev.location_ids,v_prev.token_hash)
  is distinct from (p_team,v_manager,v_email,v_sites,v_hash)
  or v_prev.revoked_at is not null or v_prev.accepted_at is not null or v_prev.expires_at<=v_now
  then raise exception 'Invitation no longer matches' using errcode='PT409'; end if;
 end if;
 perform 1 from public.team_locations l where l.team_id=p_team and l.id=any(v_sites) and l.is_active order by l.id for share;
 get diagnostics v_n=row_count;
 if v_n<>cardinality(v_sites) then raise exception 'Active team locations required' using errcode='42501'; end if;
 perform sakura_external_provision_315.lock_invite_manager(p_team);
 if v_prev.request_id is not null then
  if v_prev.expires_at<=clock_timestamp() then raise exception 'Invitation no longer matches' using errcode='PT409'; end if;
  return p_request;
 end if;
 v_now:=clock_timestamp();
 if exists(select from sakura_external_provision_315.coach_invites i where i.team_id=p_team and i.intended_email=v_email
 and i.accepted_at is null and i.revoked_at is null and i.expires_at>v_now)
 then raise exception 'Pending invitation already exists' using errcode='PT409'; end if;
 insert into sakura_external_provision_315.coach_invites(request_id,team_id,manager_id,intended_email,token_hash,location_ids,created_at,expires_at)
 values(p_request,p_team,v_manager,v_email,v_hash,v_sites,v_now,v_now+interval '7 days');
 return p_request;
end $body$;

-- Only the issuing team's initial manager can inspect invitation status.
-- The token (including its digest) is never returned. List is not an auth
-- directory search, and includes only the manager's explicitly entered emails.
create function public.external_manager_coach_invites_315(p_team uuid)
returns table(request_id uuid,intended_email text,location_ids uuid[],expires_at timestamptz,status text)
language plpgsql security definer set search_path='' as $body$
declare v_manager uuid;
begin
 v_manager:=sakura_external_provision_315.lock_invite_manager(p_team);
 return query select i.request_id,i.intended_email,i.location_ids,i.expires_at,
 case when i.revoked_at is not null then 'revoked' when i.accepted_at is not null then 'accepted'
 when i.expires_at<=clock_timestamp() then 'expired' else 'pending' end
 from sakura_external_provision_315.coach_invites i
 where i.team_id=p_team and i.manager_id=v_manager order by i.created_at desc,i.request_id;
end $body$;

-- Exact post-write confirmation, even if manager history is very large.
-- A request ID alone cannot confirm that a lost issuance used this token.
create function public.external_manager_coach_invite_state_315(p_team uuid,p_request uuid,p_token uuid)
returns table(request_id uuid,intended_email text,location_ids uuid[],expires_at timestamptz,status text)
language plpgsql security definer set search_path='' as $body$
declare v_manager uuid;
begin
 v_manager:=sakura_external_provision_315.lock_invite_manager(p_team);
 return query select i.request_id,i.intended_email,i.location_ids,i.expires_at,
 case when i.revoked_at is not null then 'revoked' when i.accepted_at is not null then 'accepted'
 when i.expires_at<=clock_timestamp() then 'expired' else 'pending' end
 from sakura_external_provision_315.coach_invites i
 where i.team_id=p_team and i.manager_id=v_manager and i.request_id=p_request
 and i.token_hash=sha256(convert_to(p_token::text,'UTF8'));
end $body$;

create function public.external_manager_revoke_coach_invite_315(p_team uuid,p_request uuid)
returns boolean language plpgsql security definer set search_path='' as $body$
declare v_manager uuid; v_inv sakura_external_provision_315.coach_invites%rowtype;
begin
 v_manager:=sakura_external_provision_315.lock_invite_manager(p_team);
 select * into v_inv from sakura_external_provision_315.coach_invites i
 where i.request_id=p_request and i.team_id=p_team and i.manager_id=v_manager for update;
 if not found then raise exception 'Invitation unavailable' using errcode='42501'; end if;
 perform sakura_external_provision_315.lock_invite_manager(p_team);
 if v_inv.accepted_at is not null then raise exception 'Invitation already accepted' using errcode='PT409'; end if;
 if v_inv.revoked_at is null then
 update sakura_external_provision_315.coach_invites set revoked_at=clock_timestamp() where request_id=p_request;
 end if;
 return true;
end $body$;

-- Accept only using current verified email and current auth session. A coach
-- is never inserted into team_members. A replay must still match the original
-- active grant (including exact scope revision); no resurrection on removal.
-- Never recycle a revision after dismissal. Old clients cannot revoke or
-- change a replacement grant using the previous appointment's revision.
alter table sakura_external_provision_315.coach_receipts add column initial_revision bigint not null default 0;
create function public.external_accept_coach_invite_315(p_token uuid)
returns uuid language plpgsql security definer set search_path='' as $body$
declare v_user uuid:=auth.uid(); v_email text; v_hash bytea; v_inv sakura_external_provision_315.coach_invites%rowtype;
 v_grant sakura_external_provision_315.coach_receipts%rowtype; v_sites uuid[]; v_initial bigint;
begin
 if v_user is null or p_token is null or coalesce(auth.jwt()->>'is_anonymous','false')<>'false'
 then raise exception 'Invitation unavailable' using errcode='42501'; end if;
 v_hash:=sha256(convert_to(p_token::text,'UTF8'));
 select * into v_inv from sakura_external_provision_315.coach_invites i where i.token_hash=v_hash;
 if not found or v_inv.manager_id=v_user then raise exception 'Invitation unavailable' using errcode='42501'; end if;
 -- Shared manager lock and per-coach advisory lock match existing grant writers.
 perform sakura_external_provision_315.lock_manager(v_inv.team_id,v_inv.manager_id,v_user);
 select lower(btrim(u.email)) into v_email from auth.users u
 where u.id=v_user and u.email is not null and u.email_confirmed_at is not null and not u.is_anonymous
 and u.deleted_at is null and (u.banned_until is null or u.banned_until<=clock_timestamp()) for share;
 if not found then raise exception 'Invitation unavailable' using errcode='42501'; end if;
 perform 1 from auth.sessions s where s.user_id=v_user and s.id::text=auth.jwt()->>'session_id'
 and (s.not_after is null or s.not_after>clock_timestamp()) for share;
 if not found then raise exception 'Invitation unavailable' using errcode='42501'; end if;
 select * into v_inv from sakura_external_provision_315.coach_invites i where i.token_hash=v_hash for update;
 if not found or v_inv.intended_email is distinct from v_email or v_inv.revoked_at is not null
 or v_inv.expires_at<=clock_timestamp() or (v_inv.accepted_by is not null and v_inv.accepted_by<>v_user)
 then raise exception 'Invitation unavailable' using errcode='42501'; end if;
 if not exists(select from auth.sessions s where s.user_id=v_user and s.id::text=auth.jwt()->>'session_id'
 and (s.not_after is null or s.not_after>clock_timestamp())) then raise exception 'Invitation unavailable' using errcode='42501'; end if;
 if v_inv.accepted_at is null and exists(select from sakura_external_provision_315.coach_receipts r where r.request_id=v_inv.request_id)
 then raise exception 'Invitation unavailable' using errcode='42501'; end if;
 if v_inv.accepted_at is not null then
  select * into v_grant from sakura_external_provision_315.coach_receipts r where r.request_id=v_inv.request_id for share;
  if not found or (v_grant.team_id,v_grant.manager_id,v_grant.coach_id,v_grant.access_kind,v_grant.scope_revision)
   is distinct from (v_inv.team_id,v_inv.manager_id,v_user,'location_coach'::text,v_grant.initial_revision)
   or v_grant.revoked_at is not null then raise exception 'Invitation unavailable' using errcode='42501'; end if;
  select array_agg(s.location_id order by s.location_id) into v_sites
  from sakura_external_provision_315.coach_location_scope s where s.request_id=v_inv.request_id;
  if v_sites is distinct from v_inv.location_ids then raise exception 'Invitation unavailable' using errcode='42501'; end if;
 end if;
 -- Existing helper validates active locations and independent membership,
 -- plus exact receipt replay, under the same advisory lock.
 perform sakura_external_provision_315.assign_location_coach(v_inv.request_id,v_inv.team_id,v_inv.manager_id,v_user,v_inv.location_ids);
 if v_inv.expires_at<=clock_timestamp() or not exists(select from auth.sessions s where s.user_id=v_user
 and s.id::text=auth.jwt()->>'session_id' and (s.not_after is null or s.not_after>clock_timestamp()))
 then raise exception 'Invitation unavailable' using errcode='42501'; end if;
 if v_inv.accepted_at is null then
 select coalesce(max(scope_revision)+1,0) into v_initial from sakura_external_provision_315.coach_receipts
 where team_id=v_inv.team_id and coach_id=v_user and revoked_at is not null;
 update sakura_external_provision_315.coach_receipts set scope_revision=v_initial,initial_revision=v_initial where request_id=v_inv.request_id;
 update sakura_external_provision_315.coach_invites set accepted_at=clock_timestamp(),accepted_by=v_user where request_id=v_inv.request_id;
 end if;
 return v_inv.team_id;
end $body$;

-- Read-only acceptance confirmation after a lost response. The raw token
-- remains private, and before acceptance the caller obtains no team details.
create function public.external_coach_invite_acceptance_315(p_token uuid)
returns uuid language plpgsql stable security definer set search_path='' as $body$
declare v_user uuid:=auth.uid(); v_inv sakura_external_provision_315.coach_invites%rowtype;
 v_is_manager boolean; v_sites uuid[];
begin
 if v_user is null or p_token is null or coalesce(auth.jwt()->>'is_anonymous','false')<>'false'
 then raise exception 'Invitation unavailable' using errcode='42501'; end if;
 select i.* into v_inv from sakura_external_provision_315.coach_invites i
 join auth.users u on u.id=v_user and lower(btrim(u.email))=i.intended_email
 where i.token_hash=sha256(convert_to(p_token::text,'UTF8')) and i.accepted_by=v_user
 and i.accepted_at is not null and i.revoked_at is null and i.expires_at>statement_timestamp();
 if not found then return null; end if;
 select sc.is_manager,sc.sites into strict v_is_manager,v_sites
 from sakura_external_provision_315.read_scope(v_inv.team_id) sc;
 if v_is_manager or v_sites is distinct from v_inv.location_ids
 or not exists(select from sakura_external_provision_315.coach_receipts r where r.request_id=v_inv.request_id
 and r.team_id=v_inv.team_id and r.coach_id=v_user and r.manager_id=v_inv.manager_id
 and r.access_kind='location_coach' and r.revoked_at is null and r.scope_revision=r.initial_revision)
 then raise exception 'Invitation unavailable' using errcode='42501'; end if;
 return v_inv.team_id;
end $body$;

-- Manager can revoke a scoped grant, not another independent role. The grant
-- receipt and prior scope/audit remain; this does not implement reappointment.
create function public.external_manager_revoke_location_coach_315(p_team uuid,p_coach uuid,p_expected_revision bigint)
returns boolean language plpgsql security definer set search_path='' as $body$
declare v_manager uuid; v_grant sakura_external_provision_315.coach_receipts%rowtype;
begin
 v_manager:=sakura_external_provision_315.lock_invite_manager(p_team);
 perform sakura_external_provision_315.lock_manager(p_team,v_manager,p_coach);
 select * into v_grant from sakura_external_provision_315.coach_receipts r
 where r.team_id=p_team and r.manager_id=v_manager and r.coach_id=p_coach and r.access_kind='location_coach' order by r.scope_revision desc limit 1 for update;
 if not found then raise exception 'Scoped grant unavailable' using errcode='42501'; end if;
 perform sakura_external_provision_315.lock_invite_manager(p_team);
 if v_grant.scope_revision is distinct from p_expected_revision then raise exception 'Assignment changed; reload' using errcode='PT409'; end if;
 return sakura_external_provision_315.revoke_coach(v_grant.request_id,p_team,v_manager,p_coach);
end $body$;

revoke all on function public.external_manager_issue_coach_invite_315(uuid,uuid,text,uuid[],uuid),
 public.external_manager_coach_invites_315(uuid),public.external_manager_coach_invite_state_315(uuid,uuid,uuid),
 public.external_manager_revoke_coach_invite_315(uuid,uuid),
 public.external_accept_coach_invite_315(uuid),public.external_coach_invite_acceptance_315(uuid),public.external_manager_revoke_location_coach_315(uuid,uuid,bigint)
 from public,anon,authenticated,service_role;
grant execute on function public.external_manager_issue_coach_invite_315(uuid,uuid,text,uuid[],uuid),
 public.external_manager_coach_invites_315(uuid),public.external_manager_coach_invite_state_315(uuid,uuid,uuid),
 public.external_manager_revoke_coach_invite_315(uuid,uuid),
 public.external_accept_coach_invite_315(uuid),public.external_coach_invite_acceptance_315(uuid),public.external_manager_revoke_location_coach_315(uuid,uuid,bigint) to authenticated;
commit;
