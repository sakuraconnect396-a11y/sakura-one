-- Review-only isolated candidate. NOT a live migration or public RPC.
begin;
do $guard$
begin
  if current_setting('sakura.isolated_external_team_test', true) is distinct from 'yes'
     or current_user <> 'postgres'
     or to_regprocedure('public.create_team(text)') is not null then
    raise exception 'Isolated external-team review only; unexpected legacy create_team';
  end if;
end
$guard$;
create schema sakura_external_provision_315;
revoke all on schema sakura_external_provision_315 from public, anon, authenticated, service_role;

-- Identifier-only receipt, never a credential or a public relation. No cascading FK:
-- deleting/revoking a team or its member must not cause a retry to recreate it.
create table sakura_external_provision_315.receipts (
  request_id uuid primary key,
  team_id uuid not null unique,
  manager_id uuid not null,
  team_name text not null,
  created_at timestamptz not null default now()
);
alter table sakura_external_provision_315.receipts enable row level security;
revoke all on sakura_external_provision_315.receipts from public, anon, authenticated, service_role;

-- No SECURITY DEFINER: intentionally requires the database operator's existing
-- rights. The verified account UUID must be matched by the operator before calling.
create function sakura_external_provision_315.provision(
  p_request uuid, p_team uuid, p_manager uuid, p_name text
) returns uuid
language plpgsql security invoker set search_path = ''
as $body$
declare
  v_name text := pg_catalog.btrim(p_name);
  v_previous sakura_external_provision_315.receipts%rowtype;
begin
  if current_user <> 'postgres' then
    raise exception 'Operator required' using errcode = '42501';
  end if;
  if p_request is null or p_team is null or p_manager is null or
     p_request = '00000000-0000-0000-0000-000000000000'::uuid or
     p_team = '00000000-0000-0000-0000-000000000000'::uuid or
     v_name is null or pg_catalog.char_length(v_name) not between 1 and 100 or
     v_name ~ '[[:cntrl:]]' then
    raise exception 'Invalid provisioning request' using errcode = '22023';
  end if;
  perform pg_catalog.pg_advisory_xact_lock(
    pg_catalog.hashtextextended('external_team_provision_315:' || p_request::text, 0));
  -- Prevent overlapping account suspension/deletion/confirmation changes.
  perform 1 from auth.users u where u.id = p_manager
    and u.email is not null and u.email_confirmed_at is not null
    and not u.is_anonymous and u.deleted_at is null
    and (u.banned_until is null or u.banned_until <= pg_catalog.clock_timestamp())
    for share;
  if not found then
    raise exception 'Verified active account required' using errcode = '42501';
  end if;

  select * into v_previous from sakura_external_provision_315.receipts
   where request_id=p_request;
  if found then
    if v_previous.team_id is distinct from p_team
       or v_previous.manager_id is distinct from p_manager
       or v_previous.team_name is distinct from v_name then
      raise exception 'Provisioning request differs from receipt' using errcode = 'PT409';
    end if;
    -- A replay only confirms; must never repair a revoked membership or a team
    -- that has since been renamed/deleted. Lock rows until confirmation finishes.
    perform 1 from public.teams where id=p_team and name=v_name for share;
    if not found then raise exception 'Team no longer matches receipt' using errcode='PT409'; end if;
    perform 1 from public.team_members where team_id=p_team and user_id=p_manager
     and role='coach' for share;
    if not found then raise exception 'Manager no longer matches receipt' using errcode='PT409'; end if;
    return p_team;
  end if;

  -- Never insert into, take over, or change a pre-existing team. In races, a
  -- different request reusing the team UUID fails at the primary/unique key.
  if exists (select from public.teams where id=p_team)
     or exists (select from sakura_external_provision_315.receipts where team_id=p_team) then
    raise exception 'Team identifier already exists' using errcode='PT409';
  end if;
  insert into public.teams(id,name,record_approval_required,direct_chat_enabled,album_member_upload_enabled)
    values (p_team,v_name,true,false,false);
  insert into public.team_members(team_id,user_id,role) values (p_team,p_manager,'coach');
  insert into public.training_team_settings(team_id,team_kind,show_fees,show_guardians)
    values (p_team,'club',true,true);
  insert into sakura_external_provision_315.receipts(request_id,team_id,manager_id,team_name)
    values (p_request,p_team,p_manager,v_name);
  return p_team;
end
$body$;
revoke all on function sakura_external_provision_315.provision(uuid,uuid,uuid,text)
  from public, anon, authenticated, service_role;
commit;
