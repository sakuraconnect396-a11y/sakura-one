-- Isolated candidate: manager can change existing scoped coach assignments without
-- granting legacy full-coach rights. Revoked grants cannot be resurrected.
begin;
do $guard$ begin
 if current_setting('sakura.isolated_external_team_test',true) is distinct from 'yes'
 or current_user<>'postgres' or to_regprocedure('sakura_external_provision_315.read_scope(uuid)') is null
 or to_regprocedure('public.create_team(text)') is not null then
 raise exception 'Isolated external-team review only'; end if;
end $guard$;
alter table sakura_external_provision_315.coach_receipts add column scope_revision bigint not null default 0 check(scope_revision>=0);
create table sakura_external_provision_315.scope_changes(
 change_id uuid primary key,request_id uuid not null references sakura_external_provision_315.coach_receipts(request_id),
 manager_id uuid not null,revision bigint not null,prior_locations uuid[] not null,new_locations uuid[] not null,
 changed_at timestamptz not null default clock_timestamp(),unique(request_id,revision)
);
alter table sakura_external_provision_315.scope_changes enable row level security;
revoke all on sakura_external_provision_315.scope_changes from public,anon,authenticated,service_role;

create function public.external_manager_location_coaches_315(p_team uuid)
returns table(coach_id uuid,account_email text,scope_revision bigint,location_ids uuid[],revoked boolean)
language plpgsql stable security definer set search_path='' as $body$
declare v_manager boolean; v_sites uuid[];
begin
 select sc.is_manager,sc.sites into strict v_manager,v_sites from sakura_external_provision_315.read_scope(p_team) sc;
 if not v_manager then raise exception 'Manager access required' using errcode='42501'; end if;
 return query select r.coach_id,u.email::text,r.scope_revision,
 coalesce(array_agg(s.location_id order by s.location_id) filter(where s.location_id is not null),array[]::uuid[]),
 r.revoked_at is not null
 from sakura_external_provision_315.coach_receipts r
 join auth.users u on u.id=r.coach_id
 left join sakura_external_provision_315.coach_location_scope s on s.request_id=r.request_id
 where r.team_id=p_team and r.manager_id=auth.uid() and r.access_kind='location_coach'
 and not exists(select from sakura_external_provision_315.coach_receipts newer where newer.team_id=r.team_id
  and newer.coach_id=r.coach_id and newer.scope_revision>r.scope_revision)
 group by r.coach_id,u.email,r.scope_revision,r.revoked_at order by r.coach_id;
end $body$;
revoke all on function public.external_manager_location_coaches_315(uuid) from public,anon,authenticated,service_role;
grant execute on function public.external_manager_location_coaches_315(uuid) to authenticated;

create function public.external_manager_change_locations_315(
 p_change uuid,p_team uuid,p_coach uuid,p_expected_revision bigint,p_locations uuid[]
) returns bigint language plpgsql security definer set search_path='' as $body$
declare v_manager boolean; v_sites uuid[]; v_user uuid:=auth.uid();
 v_grant sakura_external_provision_315.coach_receipts%rowtype;
 v_change sakura_external_provision_315.scope_changes%rowtype;
 v_old uuid[]; v_new uuid[]; v_count int;
begin
 if p_change is null or p_change='00000000-0000-0000-0000-000000000000'::uuid
 or p_team is null or p_coach is null or p_expected_revision is null or p_expected_revision<0
 or p_locations is null or cardinality(p_locations)=0 or array_position(p_locations,null) is not null
 then raise exception 'Explicit assignment required' using errcode='22023'; end if;
 select array_agg(distinct x order by x) into v_new from unnest(p_locations) x;
 if cardinality(v_new)<>cardinality(p_locations) then raise exception 'Duplicate location' using errcode='22023'; end if;
 select sc.is_manager,sc.sites into strict v_manager,v_sites from sakura_external_provision_315.read_scope(p_team) sc;
 if not v_manager then raise exception 'Manager access required' using errcode='42501'; end if;
 perform sakura_external_provision_315.lock_manager(p_team,v_user,p_coach);
 perform 1 from auth.sessions s where s.user_id=v_user and s.id::text=auth.jwt()->>'session_id'
 and (s.not_after is null or s.not_after>clock_timestamp()) for share;
 if not found then raise exception 'Manager session expired' using errcode='42501'; end if;
 -- Same row is shared-locked by scoped writers. No change can pass a writer
 -- that has already authorized, and subsequent writers see the new scope.
 select * into v_grant from sakura_external_provision_315.coach_receipts r
 where r.team_id=p_team and r.manager_id=v_user and r.coach_id=p_coach and r.access_kind='location_coach'
 and r.revoked_at is null for update;
 if not found then raise exception 'Active scoped coach required' using errcode='42501'; end if;
 perform 1 from auth.users u where u.id=p_coach and u.email_confirmed_at is not null and u.email is not null
 and not u.is_anonymous and u.deleted_at is null and (u.banned_until is null or u.banned_until<=clock_timestamp()) for share;
 if not found or exists(select from public.team_members where team_id=p_team and user_id=p_coach)
 or exists(select from public.staff_permissions_040 where team_id=p_team and user_id=p_coach) then
 raise exception 'Scoped account unavailable' using errcode='42501'; end if;
 perform 1 from public.team_locations l where l.team_id=p_team and l.id=any(v_new) and l.is_active order by l.id for share;
 get diagnostics v_count=row_count;
 if v_count<>cardinality(v_new) then raise exception 'Active locations in same team required' using errcode='42501'; end if;
 select coalesce(array_agg(s.location_id order by s.location_id),array[]::uuid[]) into v_old
 from sakura_external_provision_315.coach_location_scope s where s.request_id=v_grant.request_id;
 perform pg_advisory_xact_lock(hashtextextended('external_scope_change_315:'||p_change::text,0));
 select * into v_change from sakura_external_provision_315.scope_changes c where c.change_id=p_change;
 if found then
  if (v_change.request_id,v_change.manager_id,v_change.revision,v_change.new_locations) is distinct from
    (v_grant.request_id,v_user,p_expected_revision+1,v_new)
  or v_grant.scope_revision<>v_change.revision or v_old is distinct from v_new then
   raise exception 'Assignment changed; reload' using errcode='PT409'; end if;
  return v_grant.scope_revision;
 end if;
 if v_grant.scope_revision<>p_expected_revision then raise exception 'Assignment changed; reload' using errcode='PT409'; end if;
 -- Recheck session after lock waits, before any scope update.
 if not exists(select from auth.sessions s where s.user_id=v_user and s.id::text=auth.jwt()->>'session_id'
 and (s.not_after is null or s.not_after>clock_timestamp())) then raise exception 'Manager session expired' using errcode='42501'; end if;
 if v_old=v_new then return v_grant.scope_revision; end if;
 delete from sakura_external_provision_315.coach_location_scope where request_id=v_grant.request_id and not location_id=any(v_new);
 insert into sakura_external_provision_315.coach_location_scope(request_id,location_id)
 select v_grant.request_id,x from unnest(v_new) x on conflict do nothing;
 update sakura_external_provision_315.coach_receipts set scope_revision=scope_revision+1 where request_id=v_grant.request_id;
 insert into sakura_external_provision_315.scope_changes(change_id,request_id,manager_id,revision,prior_locations,new_locations)
 values(p_change,v_grant.request_id,v_user,p_expected_revision+1,v_old,v_new);
 return p_expected_revision+1;
end $body$;
revoke all on function public.external_manager_change_locations_315(uuid,uuid,uuid,bigint,uuid[]) from public,anon,authenticated,service_role;
grant execute on function public.external_manager_change_locations_315(uuid,uuid,uuid,bigint,uuid[]) to authenticated;
commit;
