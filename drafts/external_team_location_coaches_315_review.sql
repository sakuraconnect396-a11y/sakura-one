-- Isolated review candidate only. Scoped coaches never receive the legacy coach role.
begin;
do $guard$ begin
 if current_setting('sakura.isolated_external_team_test',true) is distinct from 'yes'
 or current_user <> 'postgres' or to_regprocedure('public.create_team(text)') is not null
 or to_regclass('sakura_external_provision_315.coach_receipts') is null then
 raise exception 'Isolated external-team review only'; end if;
end $guard$;
create table sakura_external_provision_315.coach_location_scope(
 request_id uuid not null references sakura_external_provision_315.coach_receipts(request_id),
 location_id uuid not null,
 primary key(request_id,location_id)
);
alter table sakura_external_provision_315.coach_location_scope enable row level security;
revoke all on sakura_external_provision_315.coach_location_scope from public,anon,authenticated,service_role;

create function sakura_external_provision_315.assign_location_coach(
 p_request uuid,p_team uuid,p_manager uuid,p_coach uuid,p_locations uuid[]
) returns uuid language plpgsql security invoker set search_path=''
as $body$
declare v_prev sakura_external_provision_315.coach_receipts%rowtype;
 v_locations uuid[]; v_existing uuid[]; v_count integer;
begin
 if p_request is null or p_request='00000000-0000-0000-0000-000000000000'::uuid
 or p_locations is null or cardinality(p_locations)=0 or array_position(p_locations,null) is not null then
  raise exception 'Explicit nonempty location selection required' using errcode='22023';
 end if;
 select array_agg(distinct x order by x) into v_locations from unnest(p_locations) x;
 if cardinality(v_locations)<>cardinality(p_locations) then raise exception 'Duplicate location' using errcode='22023'; end if;
 perform sakura_external_provision_315.lock_manager(p_team,p_manager,p_coach);
 perform 1 from auth.users u where u.id=p_coach and u.email is not null and u.email_confirmed_at is not null
 and not u.is_anonymous and u.deleted_at is null and (u.banned_until is null or u.banned_until<=pg_catalog.clock_timestamp()) for share;
 if not found then raise exception 'Verified active coach required' using errcode='42501'; end if;
 -- Lock every explicitly selected live site; no name match, foreign team, or inactive site.
 perform 1 from public.team_locations l where l.team_id=p_team and l.id=any(v_locations) and l.is_active order by l.id for share;
 get diagnostics v_count = row_count;
 if v_count <> cardinality(v_locations) then raise exception 'Location unavailable in this team' using errcode='42501'; end if;
 if exists(select from public.team_members where team_id=p_team and user_id=p_coach)
 or exists(select from public.staff_permissions_040 where team_id=p_team and user_id=p_coach) then
  raise exception 'Independent permission conflicts with location grant' using errcode='PT409'; end if;
 select * into v_prev from sakura_external_provision_315.coach_receipts where request_id=p_request for update;
 if found then
  select array_agg(location_id order by location_id) into v_existing from sakura_external_provision_315.coach_location_scope where request_id=p_request;
  if v_prev.team_id is distinct from p_team or v_prev.manager_id is distinct from p_manager
  or v_prev.coach_id is distinct from p_coach or v_prev.access_kind<>'location_coach'
  or v_prev.revoked_at is not null or v_locations is distinct from v_existing then
   raise exception 'Location assignment conflicts or revoked' using errcode='PT409'; end if;
  return p_coach;
 end if;
 if exists(select from sakura_external_provision_315.coach_receipts where team_id=p_team and coach_id=p_coach) then
  -- Only a newly issued, verified invitation may begin a new appointment.
  if to_regclass('sakura_external_provision_315.coach_invites') is null then
   raise exception 'Historical assignment' using errcode='PT409'; end if;
  if not exists(select from sakura_external_provision_315.coach_invites i join auth.users u on u.id=p_coach
   where i.request_id=p_request and i.manager_id=p_manager and i.team_id=p_team
   and auth.uid()=p_coach and i.intended_email=lower(btrim(u.email)) and i.location_ids=v_locations
   and i.accepted_at is null and i.revoked_at is null and i.expires_at>clock_timestamp()
   and not exists(select from sakura_external_provision_315.coach_receipts h where h.team_id=p_team and h.coach_id=p_coach
    and (h.access_kind<>'location_coach' or h.revoked_at is null or h.revoked_at>=i.created_at))) then
   raise exception 'Fresh invitation required' using errcode='PT409'; end if;
 end if;
 insert into sakura_external_provision_315.coach_receipts(request_id,team_id,manager_id,coach_id,access_kind)
  values(p_request,p_team,p_manager,p_coach,'location_coach');
 insert into sakura_external_provision_315.coach_location_scope(request_id,location_id)
  select p_request,x from unnest(v_locations) x;
 return p_coach;
end $body$;
revoke all on function sakura_external_provision_315.assign_location_coach(uuid,uuid,uuid,uuid,uuid[])
 from public,anon,authenticated,service_role;

-- Every scoped API checks the authenticated live session as well as the grant.
-- Private schema remains inaccessible to browser roles.
create function sakura_external_provision_315.read_scope(p_team uuid)
returns table(is_manager boolean, sites uuid[])
language plpgsql stable security invoker set search_path=''
as $body$
declare v_user uuid := auth.uid(); v_manager boolean; v_sites uuid[];
begin
 if v_user is null or p_team is null or not exists(select from auth.users u
 join auth.sessions sess on sess.user_id=u.id
 where u.id=v_user and sess.id::text=auth.jwt()->>'session_id'
 and coalesce(auth.jwt()->>'is_anonymous','false')='false'
 and (sess.not_after is null or sess.not_after>pg_catalog.statement_timestamp())
 and u.email is not null and u.email_confirmed_at is not null and not u.is_anonymous and u.deleted_at is null
 and (u.banned_until is null or u.banned_until<=pg_catalog.statement_timestamp())) then
  raise exception 'Access unavailable' using errcode='42501'; end if;
 select exists(select from sakura_external_provision_315.receipts r join public.team_members m
 on m.team_id=r.team_id and m.user_id=r.manager_id and m.role='coach'
 where r.team_id=p_team and r.manager_id=v_user) into v_manager;
 if v_manager then return query select true,array[]::uuid[]; return; end if;
 if exists(select from public.team_members m where m.team_id=p_team and m.user_id=v_user)
 or exists(select from public.staff_permissions_040 s where s.team_id=p_team and s.user_id=v_user)
 or not exists(select from sakura_external_provision_315.coach_receipts r
  join sakura_external_provision_315.receipts initial on initial.team_id=r.team_id and initial.manager_id=r.manager_id
  join public.team_members manager on manager.team_id=r.team_id and manager.user_id=r.manager_id and manager.role='coach'
  join auth.users u on u.id=r.manager_id
  where r.team_id=p_team and r.coach_id=v_user and r.access_kind='location_coach' and r.revoked_at is null
  and u.email_confirmed_at is not null and u.email is not null and not u.is_anonymous and u.deleted_at is null
  and (u.banned_until is null or u.banned_until<=pg_catalog.statement_timestamp())) then
  raise exception 'Access unavailable' using errcode='42501'; end if;
 select coalesce(array_agg(l.id order by l.id),array[]::uuid[]) into v_sites
 from sakura_external_provision_315.coach_receipts r
 join sakura_external_provision_315.coach_location_scope s on s.request_id=r.request_id
 join public.team_locations l on l.team_id=r.team_id and l.id=s.location_id and l.is_active
 where r.team_id=p_team and r.coach_id=v_user and r.access_kind='location_coach' and r.revoked_at is null;
 return query select false,v_sites;
end $body$;
revoke all on function sakura_external_provision_315.read_scope(uuid) from public,anon,authenticated,service_role;

-- Narrow roster projection; never grant broad team membership.
create function public.external_location_roster_315(p_team uuid)
returns table(athlete_id uuid, athlete_name text, grade text, event text, status text, location_id uuid, location_name text)
language plpgsql stable security definer set search_path=''
as $body$
declare v_manager boolean; v_sites uuid[];
begin
 select sc.is_manager,sc.sites into strict v_manager,v_sites
 from sakura_external_provision_315.read_scope(p_team) sc;
 return query select a.id,a.name,a.grade,a.event,a.status,l.id,l.name
 from public.athletes a left join public.athlete_locations al on al.team_id=a.team_id and al.athlete_id=a.id
 left join public.team_locations l on l.team_id=a.team_id and l.id=al.location_id
 where a.team_id=p_team and (v_manager or (l.is_active and l.id=any(v_sites)))
 order by a.id,l.id;
end $body$;
revoke all on function public.external_location_roster_315(uuid) from public,anon,authenticated,service_role;
grant execute on function public.external_location_roster_315(uuid) to authenticated;
commit;
