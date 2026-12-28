begin;
set local search_path=pg_catalog,public;set local lock_timeout='5s';set local statement_timeout='60s';
lock table public.athletes,public.parent_links,public.team_members,public.team_invites in share row exclusive mode;
do $exit_guard$ begin
 if (select count(*)::text||':'||md5(string_agg(component||':'||md5(contract::text),E'\n' order by component collate "C")) from (-- Read only: schema metadata and function digests, effective grants; never reads app rows or returns function bodies.
-- Run with search_path=pg_catalog,public in the SAME transaction on both catalogs.
with rels as (
 select c.*, n.nspname as schema_name, n.nspname||'.'||c.relname as key
 from pg_class c join pg_namespace n on n.oid=c.relnamespace
 where (n.nspname='public' and c.relname in
 ('teams','team_members','athletes','parent_links','competition_records','training_logs','team_invites','team_ranking_visibility_v1','team_ranking_consent_v1'))
 or (n.nspname='private' and c.relname in ('historical_team_visibility_v1','historical_record_consents_v1','historical_record_departure_v1','former_athlete_exit_receipts_v1','former_athlete_exit_corrections_v1','former_athlete_exit_tickets_v1','grow_up_graduation_source_v1','grow_up_graduate_credits_v1'))
), funcs as (
 select p.*, n.nspname as schema_name,
 n.nspname||'.'||p.proname||'('||oidvectortypes(p.proargtypes)||')' as key
 from pg_proc p join pg_namespace n on n.oid=p.pronamespace
 where p.prokind='f' and (
 (n.nspname in ('public','private') and (p.proname ~ '(^ranking_.*_v1$|^historical_.*_v1$|^former_athlete_.*_v1$|^rehearse_former_athlete_.*_v1$|^prepare_former_athlete_.*_v1$|^confirm_former_athlete_.*_v1$|^has_grow_up_graduate_credit_v1$|^create_invite$|^accept_invite$|^revoke_invite$|^get_team_rankings$|^is_team_coach$|^is_team_member$|^diary_guard_113$|^can_manage_attendance$|^reset_ranking_consent_on_membership_change$)'
 or p.oid in (select tgfoid from pg_trigger where tgrelid in (select oid from rels) and not tgisinternal)))
 or (n.nspname='auth' and p.proname='uid'))
), components as (
 select 'provider:auth.jwt' component,jsonb_build_object('definition_md5',md5(pg_get_functiondef('auth.jwt()'::regprocedure)),'owner',pg_get_userbyid((select proowner from pg_proc where oid='auth.jwt()'::regprocedure))) contract
 union all
 select 'provider:auth.sessions',jsonb_build_object('rls',(select relrowsecurity from pg_class where oid='auth.sessions'::regclass),
   'columns',(select jsonb_agg(jsonb_build_array(attname,format_type(atttypid,atttypmod),attnotnull) order by attname) from pg_attribute where attrelid='auth.sessions'::regclass and attname in ('id','user_id','not_after')),
   'select',(select jsonb_object_agg(role,has_table_privilege(role,'auth.sessions','select')) from (values('postgres'),('anon'),('authenticated'),('service_role')) r(role)))
 union all
 select 'function:'||key as component,jsonb_build_object(
  'definition_md5',md5(pg_get_functiondef(oid)),'owner',pg_get_userbyid(proowner),
  'anon_execute',has_function_privilege('anon',oid,'execute'),
  'authenticated_execute',has_function_privilege('authenticated',oid,'execute'),
  'public_execute',exists(select from aclexplode(coalesce(proacl,acldefault('f',proowner))) a where grantee=0 and privilege_type='EXECUTE'),
  'acl',coalesce((select jsonb_agg(jsonb_build_array(case when a.grantee=0 then 'PUBLIC' else pg_get_userbyid(a.grantee) end,a.privilege_type,a.is_grantable) order by case when a.grantee=0 then 'PUBLIC' else pg_get_userbyid(a.grantee) end,a.privilege_type,a.is_grantable) from aclexplode(coalesce(proacl,acldefault('f',proowner))) a),'[]'::jsonb)
 ) as contract from funcs
 union all
 select 'relation:'||key,jsonb_build_object('kind',relkind,'owner',pg_get_userbyid(relowner),
  'rls',relrowsecurity,'force_rls',relforcerowsecurity,'options',reloptions,
  'definition',case when relkind in ('v','m') then pg_get_viewdef(oid,false) end,
  'grants',(select jsonb_object_agg(role_name,jsonb_build_array(
     has_table_privilege(role_name,r.oid,'select'),has_table_privilege(role_name,r.oid,'insert'),
     has_table_privilege(role_name,r.oid,'update'),has_table_privilege(role_name,r.oid,'delete'),
     has_table_privilege(role_name,r.oid,'truncate'),has_table_privilege(role_name,r.oid,'references'),
     has_table_privilege(role_name,r.oid,'trigger'))) from (values('anon'),('authenticated')) roles(role_name))
 ) from rels r
 union all
 select 'column:'||r.key||'.'||a.attname,jsonb_build_object('type',format_type(a.atttypid,a.atttypmod),
 'null',not a.attnotnull,'default',pg_get_expr(d.adbin,d.adrelid),'generated',a.attgenerated,'identity',a.attidentity,
 'grants',(select jsonb_object_agg(role_name,jsonb_build_array(
   has_column_privilege(role_name,r.oid,a.attnum,'select'),
   has_column_privilege(role_name,r.oid,a.attnum,'insert'),
   has_column_privilege(role_name,r.oid,a.attnum,'update'),
   has_column_privilege(role_name,r.oid,a.attnum,'references'))) from (values('anon'),('authenticated')) roles(role_name)))
 from rels r join pg_attribute a on a.attrelid=r.oid and a.attnum>0 and not a.attisdropped
 left join pg_attrdef d on d.adrelid=r.oid and d.adnum=a.attnum
 union all
 select 'policy:'||r.key||'.'||p.polname,jsonb_build_object('command',p.polcmd,'permissive',p.polpermissive,
 'roles',(select jsonb_agg(case when x=0 then 'PUBLIC' else pg_get_userbyid(x) end order by case when x=0 then 'PUBLIC' else pg_get_userbyid(x) end) from unnest(p.polroles) x),
 'using',pg_get_expr(p.polqual,p.polrelid),'check',pg_get_expr(p.polwithcheck,p.polrelid))
 from rels r join pg_policy p on p.polrelid=r.oid
 union all
 select 'constraint:'||r.key||'.'||c.conname,jsonb_build_object('definition',pg_get_constraintdef(c.oid,false),'validated',c.convalidated)
 from rels r join pg_constraint c on c.conrelid=r.oid
 union all
 select 'index:'||r.key||'.'||c.relname,jsonb_build_object('definition',pg_get_indexdef(i.indexrelid),
 'valid',i.indisvalid,'ready',i.indisready)
 from rels r join pg_index i on i.indrelid=r.oid join pg_class c on c.oid=i.indexrelid
 union all
 select 'trigger:'||r.key||'.'||t.tgname,jsonb_build_object('definition',pg_get_triggerdef(t.oid,false),'enabled',t.tgenabled)
 from rels r join pg_trigger t on t.tgrelid=r.oid where not t.tgisinternal
 union all
 select 'schema:'||n.nspname,jsonb_build_object('owner',pg_get_userbyid(n.nspowner),
 'anon_usage',has_schema_privilege('anon',n.oid,'usage'),'anon_create',has_schema_privilege('anon',n.oid,'create'),
 'authenticated_usage',has_schema_privilege('authenticated',n.oid,'usage'),'authenticated_create',has_schema_privilege('authenticated',n.oid,'create'))
 from pg_namespace n where n.nspname in ('public','private')
 union all
 select 'role:'||rolname,jsonb_build_object('superuser',rolsuper,'bypass_rls',rolbypassrls,'create_role',rolcreaterole,'inherit',rolinherit)
 from pg_roles where rolname in ('anon','authenticated')
)
select component,contract from components order by component collate "C") s) is distinct from '290:00aba520cee0f8f62b71d448d1a4353c' then raise exception 'Reviewed exit catalog mismatch: before';end if;
end $exit_guard$;
-- Candidate only: apply after real catalog, exit/role/receipt/rollback and compatibility gates.
-- Local rehearsal only. Do not add to the deployment or Data API.
-- Requires the exit preview and athlete-first invitation candidates.

create table private.former_athlete_exit_receipts_v1 (
 request_id uuid primary key,
 team_id uuid not null,
 athlete_id uuid not null,
 actor_id uuid not null,
 exit_status text not null check (exit_status in ('graduated','withdrawn')),
 confirmed_review jsonb not null,
 grow_up_reviewed boolean not null,
 vetted_beneficiary_id uuid references auth.users(id) on delete set null,
 transaction_id xid8 not null,
 completed_at timestamptz not null default clock_timestamp(),
 unique(team_id,athlete_id)
);
alter table private.former_athlete_exit_receipts_v1 enable row level security;
revoke all on table private.former_athlete_exit_receipts_v1 from public,anon,authenticated;

-- Sandbox-only configuration. No team is configured out of the box.
-- An operator must identify the single SAKURA GROW UP team by UUID
-- and designate its representative. The team display name is never used.
create table private.grow_up_graduation_source_v1 (
 singleton boolean primary key default true check (singleton),
 team_id uuid not null references public.teams(id),
 representative_id uuid not null references auth.users(id)
);
create table private.grow_up_graduate_credits_v1 (
 request_id uuid primary key references private.former_athlete_exit_receipts_v1(request_id),
 beneficiary_id uuid not null references auth.users(id) on delete cascade,
 recorded_at timestamptz not null default clock_timestamp()
);
create index grow_up_graduate_credits_beneficiary_v1
 on private.grow_up_graduate_credits_v1(beneficiary_id);
alter table private.grow_up_graduation_source_v1 enable row level security;
alter table private.grow_up_graduate_credits_v1 enable row level security;
revoke all on table private.grow_up_graduation_source_v1,
 private.grow_up_graduate_credits_v1 from public,anon,authenticated;

-- Separate, append-only history; the original decision stays unchanged.
create table private.former_athlete_exit_corrections_v1 (
 request_id uuid primary key,
 sequence_no bigint generated always as identity unique,
 exit_request_id uuid not null references private.former_athlete_exit_receipts_v1(request_id),
 previous_decision_id uuid not null,
 actor_id uuid not null,
 from_status text not null check (from_status in ('graduated','withdrawn')),
 to_status text not null check (to_status in ('graduated','withdrawn') and to_status<>from_status),
 reason_code text not null check (reason_code in ('classification_error','reviewed_evidence')),
 transaction_id xid8 not null,
 corrected_at timestamptz not null default clock_timestamp(),
 unique(exit_request_id,previous_decision_id)
);
create index former_exit_corrections_latest_v1
 on private.former_athlete_exit_corrections_v1(exit_request_id,sequence_no desc);
create index former_exit_receipts_vetted_beneficiary_v1
 on private.former_athlete_exit_receipts_v1(vetted_beneficiary_id);
alter table private.former_athlete_exit_corrections_v1 enable row level security;
revoke all on table private.former_athlete_exit_corrections_v1 from public,anon,authenticated;

-- Internal check for future paid app content only. No public RPC, billing
-- change, access to team records, or free individual coaching.
create function private.has_grow_up_graduate_credit_v1(p_beneficiary uuid)
returns boolean language sql stable security invoker set search_path='' as $$
 select exists (
  select from private.former_athlete_exit_receipts_v1 r
  left join lateral (
   select c.to_status from private.former_athlete_exit_corrections_v1 c
   where c.exit_request_id=r.request_id order by c.sequence_no desc limit 1
  ) latest on true
  where r.vetted_beneficiary_id=p_beneficiary
   and coalesce(latest.to_status,r.exit_status)='graduated'
 )
$$;
revoke all on function private.has_grow_up_graduate_credit_v1(uuid) from public,anon,authenticated;


-- The old profile editor can write athletes.status. The trigger checks the
-- final row and trusts only an exact private receipt from this transaction,
-- never a caller flag or a receipt from a previous request.
create function private.guard_former_athlete_status_v1()
returns trigger language plpgsql security definer set search_path='' as $$
begin
 if tg_op='INSERT' then
  if new.status in ('active','paused') then return null; end if;
 elsif old.status is not distinct from new.status then
  return null;
 elsif old.status in ('active','paused') then
  if new.status in ('active','paused') then return null; end if;
  if new.status in ('graduated','withdrawn') and exists (
   select 1 from private.former_athlete_exit_receipts_v1 r
   where r.team_id=new.team_id and r.athlete_id=new.id
    and r.exit_status=new.status and r.actor_id=auth.uid()
    and r.transaction_id=pg_current_xact_id_if_assigned()
  ) then return null; end if;
 elsif old.status in ('graduated','withdrawn') and new.status in ('graduated','withdrawn')
    and old.id=new.id and old.team_id=new.team_id and exists (
   select 1 from private.former_athlete_exit_corrections_v1 c
   join private.former_athlete_exit_receipts_v1 r on r.request_id=c.exit_request_id
   where r.team_id=new.team_id and r.athlete_id=new.id
    and c.from_status=old.status and c.to_status=new.status and c.actor_id=auth.uid()
    and c.transaction_id=pg_current_xact_id_if_assigned()
    and c.sequence_no=(select max(n.sequence_no) from private.former_athlete_exit_corrections_v1 n
     where n.exit_request_id=r.request_id)
  ) then return null;
 end if;
 raise exception 'Roster exit requires the reviewed workflow' using errcode='42501';
end $$;
revoke all on function private.guard_former_athlete_status_v1() from public,anon,authenticated;
create trigger guard_former_athlete_status_v1
 after insert or update on public.athletes
 for each row execute function private.guard_former_athlete_status_v1();

-- Compare the exact affected sets, not just the counts shown in the public
-- preview. Neither identity lists nor the digest are exposed by the Data API.
create function private.former_athlete_exit_review_v1(p_team uuid,p_athlete uuid,p_status text)
returns jsonb language plpgsql stable security invoker set search_path='' as $$
declare
 impact jsonb := private.former_athlete_exit_preview_v1(p_team,p_athlete,p_status);
 snapshot jsonb;
begin
 select jsonb_build_array(auth.uid(),p_team,p_athlete,impact,
  (select s.representative_id from private.grow_up_graduation_source_v1 s where s.team_id=p_team),
  (select jsonb_build_array(a.user_id,exists(select 1 from public.team_members m where m.team_id=a.team_id and m.user_id=a.user_id and m.role='athlete')) from public.athletes a where a.team_id=p_team and a.id=p_athlete),
  coalesce((select jsonb_agg(jsonb_build_array(l.parent_user_id,
   coalesce((select jsonb_agg(m.role order by m.role) from public.team_members m where m.team_id=l.team_id and m.user_id=l.parent_user_id),'[]'::jsonb),
   coalesce((select jsonb_agg(s.athlete_id order by s.athlete_id)
    from public.parent_links s join public.athletes a on a.team_id=s.team_id and a.id=s.athlete_id
    where s.team_id=p_team and s.athlete_id<>p_athlete and s.parent_user_id=l.parent_user_id
       and a.status in ('active','paused')),'[]'::jsonb)) order by l.parent_user_id)
   from public.parent_links l
   where l.team_id=p_team and l.athlete_id=p_athlete),'[]'::jsonb),
  coalesce((select jsonb_agg(jsonb_build_array(i.id,i.role,extract(epoch from i.expires_at))
                             order by i.id)
   from public.team_invites i where i.team_id=p_team and i.athlete_id=p_athlete
     and i.used_at is null and i.revoked_at is null and i.expires_at>statement_timestamp()),'[]'::jsonb)
 ) into snapshot;
 return jsonb_build_object('version',1,'impact',impact,
  'fingerprint',encode(sha256(convert_to(snapshot::text,'UTF8')),'hex'));
end $$;
revoke all on function private.former_athlete_exit_review_v1(uuid,uuid,text) from public,anon,authenticated;

create function private.rehearse_former_athlete_exit_v1(
 p_team uuid,p_athlete uuid,p_status text,p_request uuid,p_confirmed_review jsonb
) returns jsonb language plpgsql security invoker set search_path='' as $$
declare
 actor uuid := private.historical_record_actor_v1();
 restored private.former_athlete_exit_receipts_v1%rowtype;
 review jsonb;
 impact jsonb;
 linked_count integer;
 invite_count integer;
 guardian_ids uuid[];
 parent_roles_removed integer;
 athlete_roles_removed integer;
 action_time timestamptz;
 saved_status text;
 representative uuid;
 beneficiary uuid;
 saved_account uuid;
 vetted_beneficiary uuid;
begin
 if actor is null or not public.is_team_coach(p_team) then
  raise exception 'Exit unavailable' using errcode='42501';
 end if;
 if p_status is null or p_status not in ('graduated','withdrawn')
    or p_request is null or jsonb_typeof(p_confirmed_review) is distinct from 'object' then
  raise exception 'Invalid exit confirmation' using errcode='22023';
 end if;

 -- A sibling's exit can change the consent scope even when it touches
 -- different rows. Serialize reviewed exits within the same team, before
 -- any athlete lock. A fresh snapshot after waiting is required.
 if current_setting('transaction_isolation') <> 'read committed' then
  raise exception 'Exit requires read committed isolation' using errcode='25000';
 end if;
 perform pg_catalog.pg_advisory_xact_lock(
  pg_catalog.hashtextextended('former_athlete_exit_v1:'||p_team::text,0));

 select s.representative_id into representative
 from private.grow_up_graduation_source_v1 s where s.team_id=p_team for share;
 if representative is not null and representative<>actor then
  raise exception 'Exit requires the designated representative' using errcode='42501';
 end if;

 select a.user_id into beneficiary from public.athletes a
 where a.team_id=p_team and a.id=p_athlete
 for update;
 if not found then raise exception 'Exit unavailable' using errcode='42501'; end if;

 perform 1 from public.team_members m
 where m.team_id=p_team and m.user_id=actor and m.role='coach'
 for share;
 if not found then raise exception 'Exit unavailable' using errcode='42501'; end if;

 select * into restored from private.former_athlete_exit_receipts_v1 where request_id=p_request;
 if found then
  if restored.team_id=p_team and restored.athlete_id=p_athlete and restored.actor_id=actor
     and restored.exit_status=p_status and restored.confirmed_review=p_confirmed_review then
   select c.to_status into saved_status from private.former_athlete_exit_corrections_v1 c
   where c.exit_request_id=restored.request_id order by c.sequence_no desc limit 1;
   if found then
    return jsonb_build_object('status',saved_status,'already_applied',true,'superseded',true);
   end if;
   return jsonb_build_object('status',p_status,'already_applied',true);
  end if;
  raise exception 'Exit request does not match' using errcode='22023';
 end if;

 if exists(select from private.former_athlete_exit_corrections_v1 c where c.request_id=p_request) then
  raise exception 'Exit request does not match' using errcode='22023';
 end if;

 -- Issuance and acceptance now take the same athlete lock first. Standalone
 -- revocation only locks the invite and does not need the athlete lock.
 perform 1 from public.team_invites i
 where i.team_id=p_team and i.athlete_id=p_athlete
   and i.used_at is null and i.revoked_at is null
 order by i.id for update;
 -- Keep the target links stable during the review and delete. The FOR UPDATE
 -- lock on the athlete also blocks new target links via the existing FK.
 perform 1 from public.parent_links l
 where l.team_id=p_team and l.athlete_id=p_athlete
 order by l.parent_user_id for update;
 select coalesce(array_agg(l.parent_user_id order by l.parent_user_id),'{}'::uuid[]) into guardian_ids from public.parent_links l
 where l.team_id=p_team and l.athlete_id=p_athlete;
 -- All app-side parent linking (accept_invite) and reviewed exits share
 -- the team advisory lock before any athlete row lock. Serialize role rows as well.
 perform 1 from public.team_members m where m.team_id=p_team
  and ((m.role='athlete' and m.user_id=beneficiary) or (m.role='parent' and m.user_id=any(guardian_ids)))
  order by m.user_id,m.role for update;
 review := private.former_athlete_exit_review_v1(p_team,p_athlete,p_status);
 if review is distinct from p_confirmed_review then
  raise exception 'Exit impact changed; review again' using errcode='40001';
 end if;

 impact := review->'impact';
 action_time := clock_timestamp();
 update public.team_invites i set revoked_at=action_time
 where i.team_id=p_team and i.athlete_id=p_athlete
   and i.used_at is null and i.revoked_at is null and i.expires_at>action_time;
 get diagnostics invite_count = row_count;


 -- Vet the original account even for withdrawals. Later corrections must
 -- not infer an account from a mutable roster field or historical raw data.
 if representative is not null and beneficiary is not null then
  perform 1 from public.team_members m
  where m.team_id=p_team and m.user_id=beneficiary and m.role='athlete' for share;
  if found then vetted_beneficiary := beneficiary; end if;
 end if;
 insert into private.former_athlete_exit_receipts_v1
 (request_id,team_id,athlete_id,actor_id,exit_status,confirmed_review,transaction_id,
  grow_up_reviewed,vetted_beneficiary_id)
 values (p_request,p_team,p_athlete,actor,p_status,review,pg_current_xact_id(),
  representative is not null,vetted_beneficiary);

 update public.athletes a set status=p_status
 where a.team_id=p_team and a.id=p_athlete and a.status in ('active','paused')
 returning a.status,a.user_id into saved_status,saved_account;
 if saved_status is distinct from p_status then
  raise exception 'Athlete is no longer enrolled' using errcode='55000';
 end if;

 if representative is not null and beneficiary is distinct from saved_account then
  raise exception 'Exit account changed; review again' using errcode='40001';
 end if;
 -- The reviewed terminal status must be set BEFORE unlinking guardians.
 -- If historical consent is installed, its status trigger can freeze the
 -- exact current consenting athlete/guardians while the roster lock and
 -- original receipt are still held. If it is absent, the same transaction
 -- simply removes the target's links as before. Any failed unlink/count
 -- check rolls back status, receipt, invites and any frozen permission.
 delete from public.parent_links l
 where l.team_id=p_team and l.athlete_id=p_athlete;
 get diagnostics linked_count = row_count;
 if linked_count is distinct from (impact->>'guardian_links')::integer
    or invite_count is distinct from (impact->>'pending_invites')::integer then
  raise exception 'Exit impact changed; review again' using errcode='40001';
 end if;

 -- Preserve the original award record, even if a later decision revokes
 -- its effect. The effective check uses the latest recorded decision.
 if p_status='graduated' and vetted_beneficiary is not null then
  insert into private.grow_up_graduate_credits_v1(request_id,beneficiary_id)
  values (p_request,vetted_beneficiary);
 end if;

 -- Remove only the former participant's athlete membership, not other roles
 -- or any record. Parent membership survives any other enrolled/paused sibling.
 delete from public.team_members m where m.team_id=p_team and m.role='athlete' and m.user_id=beneficiary
   and not exists(select 1 from public.athletes a where a.team_id=p_team and a.user_id=m.user_id and a.status in ('active','paused'));
 get diagnostics athlete_roles_removed=row_count;
 delete from public.team_members m where m.team_id=p_team and m.role='parent' and m.user_id=any(guardian_ids)
   and not exists(select 1 from public.parent_links l join public.athletes a on (a.team_id,a.id)=(l.team_id,l.athlete_id)
     where l.team_id=p_team and l.parent_user_id=m.user_id and a.status in ('active','paused'));
 get diagnostics parent_roles_removed=row_count;
 if parent_roles_removed is distinct from (impact->>'parent_team_memberships_without_other_enrolled_athletes')::integer then
  raise exception 'Exit membership impact changed; review again' using errcode='40001';
 end if;
 return jsonb_build_object('status',p_status,'already_applied',false,
  'guardian_links_removed',linked_count,'pending_invites_revoked',invite_count,
  'parent_roles_removed',parent_roles_removed,'athlete_roles_removed',athlete_roles_removed);
end $$;
revoke all on function private.rehearse_former_athlete_exit_v1(uuid,uuid,text,uuid,jsonb) from public,anon,authenticated;

-- Sandbox owner invokes this only as the currently designated coach.
-- No client grant and no restore of membership, guardians or invitations.
create function private.rehearse_former_athlete_exit_correction_v1(
 p_team uuid,p_athlete uuid,p_previous_decision uuid,p_status text,p_reason text,p_request uuid
) returns jsonb language plpgsql security invoker set search_path='' as $$
declare
 actor uuid := auth.uid();
 original private.former_athlete_exit_receipts_v1%rowtype;
 prior private.former_athlete_exit_corrections_v1%rowtype;
 decision uuid;
 effective_status text;
 roster_status text;
 roster_account uuid;
 saved_status text;
 saved_account uuid;
begin
 if actor is null or p_team is null or not public.is_team_coach(p_team) then
  raise exception 'Exit correction unavailable' using errcode='42501';
 end if;
 if p_previous_decision is null or p_request is null
    or p_status is null or p_status not in ('graduated','withdrawn')
    or p_reason is null or p_reason not in ('classification_error','reviewed_evidence') then
  raise exception 'Invalid exit correction' using errcode='22023';
 end if;
 if current_setting('transaction_isolation') <> 'read committed' then
  raise exception 'Exit requires read committed isolation' using errcode='25000';
 end if;
 perform pg_catalog.pg_advisory_xact_lock(
  pg_catalog.hashtextextended('former_athlete_exit_v1:'||p_team::text,0));
 perform 1 from private.grow_up_graduation_source_v1 s
 where s.team_id=p_team and s.representative_id=actor for share;
 if not found then raise exception 'Exit correction unavailable' using errcode='42501'; end if;
 select a.status,a.user_id into roster_status,roster_account from public.athletes a
 where a.team_id=p_team and a.id=p_athlete for update;
 if not found then raise exception 'Exit correction unavailable' using errcode='42501'; end if;
 perform 1 from public.team_members m
 where m.team_id=p_team and m.user_id=actor and m.role='coach' for share;
 if not found then raise exception 'Exit correction unavailable' using errcode='42501'; end if;

 select * into original from private.former_athlete_exit_receipts_v1 r
 where r.team_id=p_team and r.athlete_id=p_athlete and r.grow_up_reviewed;
 if not found then raise exception 'No reviewed exit to correct' using errcode='55000'; end if;
 select c.request_id,c.to_status into decision,effective_status
 from private.former_athlete_exit_corrections_v1 c
 where c.exit_request_id=original.request_id order by c.sequence_no desc limit 1;
 decision:=coalesce(decision,original.request_id);
 effective_status:=coalesce(effective_status,original.exit_status);

 select * into prior from private.former_athlete_exit_corrections_v1 c where c.request_id=p_request;
 if found then
  if prior.exit_request_id=original.request_id and prior.actor_id=actor
    and prior.previous_decision_id=p_previous_decision and prior.to_status=p_status
    and prior.reason_code=p_reason then
   return jsonb_build_object('status',effective_status,'already_applied',true,
    'superseded',decision<>p_request);
  end if;
  raise exception 'Exit correction request does not match' using errcode='22023';
 end if;
 if decision<>p_previous_decision or roster_status is distinct from effective_status then
  raise exception 'Exit decision changed; review again' using errcode='40001';
 end if;
 if p_status=effective_status or exists(
  select from private.former_athlete_exit_receipts_v1 r where r.request_id=p_request
 ) then
  raise exception 'Invalid exit correction' using errcode='22023';
 end if;
 if p_status='graduated' and original.vetted_beneficiary_id is not null
   and original.vetted_beneficiary_id is distinct from roster_account then
  raise exception 'Exit account changed; review separately' using errcode='40001';
 end if;

 insert into private.former_athlete_exit_corrections_v1
 (request_id,exit_request_id,previous_decision_id,actor_id,from_status,to_status,reason_code,transaction_id)
 values (p_request,original.request_id,decision,actor,effective_status,p_status,p_reason,pg_current_xact_id());
 update public.athletes a set status=p_status where a.team_id=p_team and a.id=p_athlete
 returning a.status,a.user_id into saved_status,saved_account;
 if saved_status is distinct from p_status or saved_account is distinct from roster_account then
  raise exception 'Exit decision changed; review again' using errcode='40001';
 end if;
 return jsonb_build_object('status',p_status,'already_applied',false,'superseded',false);
end $$;
revoke all on function private.rehearse_former_athlete_exit_correction_v1(uuid,uuid,uuid,text,text,uuid)
 from public,anon,authenticated;

-- Disposable database only. Requires the private exit rehearsal.
-- No Data API wrapper, app role grants, site, or deployment changes.

create table private.former_athlete_exit_tickets_v1 (
 ticket_id uuid primary key default gen_random_uuid(),
 team_id uuid not null,
 athlete_id uuid not null,
 actor_id uuid not null,
 session_id uuid not null,
 exit_status text not null check (exit_status in ('graduated','withdrawn')),
 review jsonb not null,
 expires_at timestamptz not null
);
create index former_athlete_exit_ticket_expiry_v1
 on private.former_athlete_exit_tickets_v1(expires_at);
alter table private.former_athlete_exit_tickets_v1 enable row level security;
revoke all on table private.former_athlete_exit_tickets_v1 from public,anon,authenticated;

create function private.prepare_former_athlete_exit_ticket_v1(
 p_team uuid,p_athlete uuid,p_status text
) returns jsonb language plpgsql security definer set search_path='' as $$
declare
 actor uuid := private.historical_record_actor_v1();
 snapshot jsonb;
 ticket uuid;
 cutoff timestamptz;
begin
 if actor is null or not public.is_team_coach(p_team) or exists(
  select from private.grow_up_graduation_source_v1 s
  where s.team_id=p_team and s.representative_id<>actor
 ) then
  raise exception 'Exit unavailable' using errcode='42501';
 end if;
 perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('former_exit_ticket_actor_v1:'||actor::text,0));
 if (select count(*) from private.former_athlete_exit_tickets_v1 q where q.actor_id=actor and q.expires_at>clock_timestamp())>=20 then raise exception 'Exit preview limit; wait' using errcode='54000';end if;
 -- No receipt is deleted. Prune only expired ephemeral tickets for this actor,
 -- and only after the complete one-day idempotent retry window.
 delete from private.former_athlete_exit_tickets_v1 q where q.actor_id=actor and q.expires_at<clock_timestamp()-interval '1 day';
 snapshot := private.former_athlete_exit_review_v1(p_team,p_athlete,p_status);
 cutoff := clock_timestamp()+interval '5 minutes';
 insert into private.former_athlete_exit_tickets_v1(team_id,athlete_id,actor_id,session_id,exit_status,review,expires_at)
 values(p_team,p_athlete,actor,(auth.jwt()->>'session_id')::uuid,p_status,snapshot,cutoff) returning ticket_id into ticket;
 return jsonb_build_object('ticket',ticket,'expires_at',cutoff,'impact',snapshot->'impact');
end $$;
revoke all on function private.prepare_former_athlete_exit_ticket_v1(uuid,uuid,text)
 from public,anon,authenticated;

-- Caller only gives the opaque ticket: target, intended decision and snapshot
-- come from the original review. A successful retry (lost response) reads
-- the existing receipt and never reapplies anything, including after expiry.
-- The operator can remove expired tickets after the one-day retry window;
-- permanent audited exit receipts are separate and are never deleted here.
create function private.confirm_former_athlete_exit_ticket_v1(p_ticket uuid)
returns jsonb language plpgsql security definer set search_path='' as $$
declare
 pending private.former_athlete_exit_tickets_v1%rowtype;
 decision jsonb;
begin
 if private.historical_record_actor_v1() is null then
  raise exception 'Exit ticket unavailable' using errcode='42501';
 end if;
 select * into pending from private.former_athlete_exit_tickets_v1 t
 where t.ticket_id=p_ticket and t.actor_id=auth.uid() and t.session_id=(auth.jwt()->>'session_id')::uuid for update;
 if not found or not public.is_team_coach(pending.team_id) then
  raise exception 'Exit ticket unavailable' using errcode='42501';
 end if;
 if clock_timestamp()>=pending.expires_at and (
  clock_timestamp()>=pending.expires_at+interval '1 day'
  or not exists(select from private.former_athlete_exit_receipts_v1 r where r.request_id=p_ticket)
 ) then
  raise exception 'Exit ticket expired; review again' using errcode='55000';
 end if;
 decision := private.rehearse_former_athlete_exit_v1(
  pending.team_id,pending.athlete_id,pending.exit_status,pending.ticket_id,pending.review);
 -- The reviewed mutation can wait on team/athlete locks. A first application
 -- completing beyond expiry must roll back along with any receipt it created.
 if decision->>'already_applied'='false' and clock_timestamp()>=pending.expires_at then
  raise exception 'Exit ticket expired; review again' using errcode='55000';
 end if;
 return decision;
end $$;
revoke all on function private.confirm_former_athlete_exit_ticket_v1(uuid)
 from public,anon,authenticated;

CREATE OR REPLACE FUNCTION public.accept_invite(p_code uuid)
 RETURNS uuid
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  inv public.team_invites%ROWTYPE;
  anchor record;
  uid uuid := auth.uid();
  accepted_at timestamptz;
BEGIN
  IF uid IS NULL THEN
    RAISE EXCEPTION 'Login required';
  END IF;

  -- Resolve the candidate without locking the invite. Every action that touches
  -- both rows must lock the athlete first, then read/lock the invite afresh.
  SELECT id, team_id, athlete_id INTO anchor
  FROM public.team_invites
  WHERE code = p_code;

  IF NOT FOUND THEN
    RAISE EXCEPTION 'Invalid invite';
  END IF;

  PERFORM pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('former_athlete_exit_v1:'||anchor.team_id::text,0));
  PERFORM 1 FROM public.athletes
  WHERE id = anchor.athlete_id
    AND team_id = anchor.team_id
    AND status = 'active'
  FOR NO KEY UPDATE;

  IF NOT FOUND THEN
    RAISE EXCEPTION 'Athlete unavailable';
  END IF;

  SELECT * INTO inv
  FROM public.team_invites
  WHERE id = anchor.id AND code = p_code
    AND team_id = anchor.team_id AND athlete_id = anchor.athlete_id
  FOR UPDATE;

  IF NOT FOUND
    OR inv.used_at IS NOT NULL
    OR inv.revoked_at IS NOT NULL
    OR inv.expires_at <= clock_timestamp()
  THEN
    RAISE EXCEPTION 'Invite unavailable';
  END IF;

  IF inv.role = 'athlete' THEN

    UPDATE public.athletes
    SET user_id = uid
    WHERE id = inv.athlete_id
      AND team_id = inv.team_id
      AND (user_id IS NULL OR user_id = uid);

    IF NOT FOUND THEN
      RAISE EXCEPTION 'Already linked';
    END IF;

  ELSIF inv.role = 'parent' THEN

    INSERT INTO public.parent_links (
      team_id, athlete_id, parent_user_id
    )
    VALUES (
      inv.team_id, inv.athlete_id, uid
    )
    ON CONFLICT DO NOTHING;

  ELSE
    RAISE EXCEPTION 'Invalid role';
  END IF;

  INSERT INTO public.team_members (
    team_id, user_id, role
  )
  VALUES (
    inv.team_id, uid, inv.role
  )
  ON CONFLICT DO NOTHING;

  -- Athlete and membership writes can wait on concurrent transactions.
  -- Reject the entire redemption if the code expired during those waits.
  accepted_at := clock_timestamp();
  IF inv.expires_at <= accepted_at THEN
    RAISE EXCEPTION 'Invite unavailable';
  END IF;

  UPDATE public.team_invites
  SET used_at = accepted_at, used_by = uid
  WHERE id = inv.id;

  RETURN inv.team_id;
END;
$function$;

grant execute on function private.prepare_former_athlete_exit_ticket_v1(uuid,uuid,text),private.confirm_former_athlete_exit_ticket_v1(uuid) to authenticated;
create function public.prepare_former_athlete_exit_ticket_v1(p_team uuid,p_athlete uuid,p_status text) returns jsonb
language sql security invoker set search_path='' as $$select private.prepare_former_athlete_exit_ticket_v1(p_team,p_athlete,p_status)$$;
create function public.confirm_former_athlete_exit_ticket_v1(p_ticket uuid) returns jsonb
language sql security invoker set search_path='' as $$select private.confirm_former_athlete_exit_ticket_v1(p_ticket)$$;
revoke all on function public.prepare_former_athlete_exit_ticket_v1(uuid,uuid,text),public.confirm_former_athlete_exit_ticket_v1(uuid) from public,anon,authenticated;
grant execute on function public.prepare_former_athlete_exit_ticket_v1(uuid,uuid,text),public.confirm_former_athlete_exit_ticket_v1(uuid) to authenticated;
do $exit_guard$ begin
 if (select count(*)::text||':'||md5(string_agg(component||':'||md5(contract::text),E'\n' order by component collate "C")) from (-- Read only: schema metadata and function digests, effective grants; never reads app rows or returns function bodies.
-- Run with search_path=pg_catalog,public in the SAME transaction on both catalogs.
with rels as (
 select c.*, n.nspname as schema_name, n.nspname||'.'||c.relname as key
 from pg_class c join pg_namespace n on n.oid=c.relnamespace
 where (n.nspname='public' and c.relname in
 ('teams','team_members','athletes','parent_links','competition_records','training_logs','team_invites','team_ranking_visibility_v1','team_ranking_consent_v1'))
 or (n.nspname='private' and c.relname in ('historical_team_visibility_v1','historical_record_consents_v1','historical_record_departure_v1','former_athlete_exit_receipts_v1','former_athlete_exit_corrections_v1','former_athlete_exit_tickets_v1','grow_up_graduation_source_v1','grow_up_graduate_credits_v1'))
), funcs as (
 select p.*, n.nspname as schema_name,
 n.nspname||'.'||p.proname||'('||oidvectortypes(p.proargtypes)||')' as key
 from pg_proc p join pg_namespace n on n.oid=p.pronamespace
 where p.prokind='f' and (
 (n.nspname in ('public','private') and (p.proname ~ '(^ranking_.*_v1$|^historical_.*_v1$|^former_athlete_.*_v1$|^rehearse_former_athlete_.*_v1$|^prepare_former_athlete_.*_v1$|^confirm_former_athlete_.*_v1$|^has_grow_up_graduate_credit_v1$|^create_invite$|^accept_invite$|^revoke_invite$|^get_team_rankings$|^is_team_coach$|^is_team_member$|^diary_guard_113$|^can_manage_attendance$|^reset_ranking_consent_on_membership_change$)'
 or p.oid in (select tgfoid from pg_trigger where tgrelid in (select oid from rels) and not tgisinternal)))
 or (n.nspname='auth' and p.proname='uid'))
), components as (
 select 'provider:auth.jwt' component,jsonb_build_object('definition_md5',md5(pg_get_functiondef('auth.jwt()'::regprocedure)),'owner',pg_get_userbyid((select proowner from pg_proc where oid='auth.jwt()'::regprocedure))) contract
 union all
 select 'provider:auth.sessions',jsonb_build_object('rls',(select relrowsecurity from pg_class where oid='auth.sessions'::regclass),
   'columns',(select jsonb_agg(jsonb_build_array(attname,format_type(atttypid,atttypmod),attnotnull) order by attname) from pg_attribute where attrelid='auth.sessions'::regclass and attname in ('id','user_id','not_after')),
   'select',(select jsonb_object_agg(role,has_table_privilege(role,'auth.sessions','select')) from (values('postgres'),('anon'),('authenticated'),('service_role')) r(role)))
 union all
 select 'function:'||key as component,jsonb_build_object(
  'definition_md5',md5(pg_get_functiondef(oid)),'owner',pg_get_userbyid(proowner),
  'anon_execute',has_function_privilege('anon',oid,'execute'),
  'authenticated_execute',has_function_privilege('authenticated',oid,'execute'),
  'public_execute',exists(select from aclexplode(coalesce(proacl,acldefault('f',proowner))) a where grantee=0 and privilege_type='EXECUTE'),
  'acl',coalesce((select jsonb_agg(jsonb_build_array(case when a.grantee=0 then 'PUBLIC' else pg_get_userbyid(a.grantee) end,a.privilege_type,a.is_grantable) order by case when a.grantee=0 then 'PUBLIC' else pg_get_userbyid(a.grantee) end,a.privilege_type,a.is_grantable) from aclexplode(coalesce(proacl,acldefault('f',proowner))) a),'[]'::jsonb)
 ) as contract from funcs
 union all
 select 'relation:'||key,jsonb_build_object('kind',relkind,'owner',pg_get_userbyid(relowner),
  'rls',relrowsecurity,'force_rls',relforcerowsecurity,'options',reloptions,
  'definition',case when relkind in ('v','m') then pg_get_viewdef(oid,false) end,
  'grants',(select jsonb_object_agg(role_name,jsonb_build_array(
     has_table_privilege(role_name,r.oid,'select'),has_table_privilege(role_name,r.oid,'insert'),
     has_table_privilege(role_name,r.oid,'update'),has_table_privilege(role_name,r.oid,'delete'),
     has_table_privilege(role_name,r.oid,'truncate'),has_table_privilege(role_name,r.oid,'references'),
     has_table_privilege(role_name,r.oid,'trigger'))) from (values('anon'),('authenticated')) roles(role_name))
 ) from rels r
 union all
 select 'column:'||r.key||'.'||a.attname,jsonb_build_object('type',format_type(a.atttypid,a.atttypmod),
 'null',not a.attnotnull,'default',pg_get_expr(d.adbin,d.adrelid),'generated',a.attgenerated,'identity',a.attidentity,
 'grants',(select jsonb_object_agg(role_name,jsonb_build_array(
   has_column_privilege(role_name,r.oid,a.attnum,'select'),
   has_column_privilege(role_name,r.oid,a.attnum,'insert'),
   has_column_privilege(role_name,r.oid,a.attnum,'update'),
   has_column_privilege(role_name,r.oid,a.attnum,'references'))) from (values('anon'),('authenticated')) roles(role_name)))
 from rels r join pg_attribute a on a.attrelid=r.oid and a.attnum>0 and not a.attisdropped
 left join pg_attrdef d on d.adrelid=r.oid and d.adnum=a.attnum
 union all
 select 'policy:'||r.key||'.'||p.polname,jsonb_build_object('command',p.polcmd,'permissive',p.polpermissive,
 'roles',(select jsonb_agg(case when x=0 then 'PUBLIC' else pg_get_userbyid(x) end order by case when x=0 then 'PUBLIC' else pg_get_userbyid(x) end) from unnest(p.polroles) x),
 'using',pg_get_expr(p.polqual,p.polrelid),'check',pg_get_expr(p.polwithcheck,p.polrelid))
 from rels r join pg_policy p on p.polrelid=r.oid
 union all
 select 'constraint:'||r.key||'.'||c.conname,jsonb_build_object('definition',pg_get_constraintdef(c.oid,false),'validated',c.convalidated)
 from rels r join pg_constraint c on c.conrelid=r.oid
 union all
 select 'index:'||r.key||'.'||c.relname,jsonb_build_object('definition',pg_get_indexdef(i.indexrelid),
 'valid',i.indisvalid,'ready',i.indisready)
 from rels r join pg_index i on i.indrelid=r.oid join pg_class c on c.oid=i.indexrelid
 union all
 select 'trigger:'||r.key||'.'||t.tgname,jsonb_build_object('definition',pg_get_triggerdef(t.oid,false),'enabled',t.tgenabled)
 from rels r join pg_trigger t on t.tgrelid=r.oid where not t.tgisinternal
 union all
 select 'schema:'||n.nspname,jsonb_build_object('owner',pg_get_userbyid(n.nspowner),
 'anon_usage',has_schema_privilege('anon',n.oid,'usage'),'anon_create',has_schema_privilege('anon',n.oid,'create'),
 'authenticated_usage',has_schema_privilege('authenticated',n.oid,'usage'),'authenticated_create',has_schema_privilege('authenticated',n.oid,'create'))
 from pg_namespace n where n.nspname in ('public','private')
 union all
 select 'role:'||rolname,jsonb_build_object('superuser',rolsuper,'bypass_rls',rolbypassrls,'create_role',rolcreaterole,'inherit',rolinherit)
 from pg_roles where rolname in ('anon','authenticated')
)
select component,contract from components order by component collate "C") s) is distinct from '371:30da79c1292ff48991ebb5f1d2350668' then raise exception 'Reviewed exit catalog mismatch: after';end if;
end $exit_guard$;

do $exit_owner$ begin
 if exists(select from auth.sessions where id='00000000-0000-0000-0000-000000000000'::uuid or user_id='00000000-0000-0000-0000-000000000000'::uuid)
 or exists(select from public.team_members where user_id='00000000-0000-0000-0000-000000000000'::uuid) then raise exception 'Synthetic actor collision';end if;
 if exists(select from private.former_athlete_exit_receipts_v1) or exists(select from private.former_athlete_exit_tickets_v1)
 or exists(select from private.former_athlete_exit_corrections_v1) or exists(select from private.grow_up_graduation_source_v1)
 or exists(select from private.grow_up_graduate_credits_v1) then raise exception 'Unexpected reviewed exit data';end if;
end $exit_owner$;
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000000',true);
select set_config('request.jwt.claims','{"sub":"00000000-0000-0000-0000-000000000000","session_id":"00000000-0000-0000-0000-000000000000","role":"authenticated"}',true);
do $exit_auth$ declare z uuid:='00000000-0000-0000-0000-000000000000';begin
 if current_user<>'authenticated' or auth.uid() is distinct from z or not row_security_active('private.former_athlete_exit_receipts_v1'::regclass)
 or not row_security_active('private.former_athlete_exit_tickets_v1'::regclass) or not row_security_active('private.former_athlete_exit_corrections_v1'::regclass)
 or not row_security_active('private.grow_up_graduation_source_v1'::regclass) or not row_security_active('private.grow_up_graduate_credits_v1'::regclass)
 or not row_security_active('public.athletes'::regclass) or not row_security_active('public.team_members'::regclass) or not row_security_active('public.parent_links'::regclass) then raise exception 'Reviewed exit RLS inactive';end if;
 if has_table_privilege(current_user,'private.former_athlete_exit_receipts_v1','select,insert,update,delete')
 or has_table_privilege(current_user,'private.former_athlete_exit_tickets_v1','select,insert,update,delete')
 or has_table_privilege(current_user,'private.former_athlete_exit_corrections_v1','select,insert,update,delete')
 or has_table_privilege(current_user,'private.grow_up_graduation_source_v1','select,insert,update,delete')
 or has_table_privilege(current_user,'private.grow_up_graduate_credits_v1','select,insert,update,delete')
 or has_function_privilege(current_user,'private.rehearse_former_athlete_exit_v1(uuid,uuid,text,uuid,jsonb)','execute')
 or has_function_privilege(current_user,'private.rehearse_former_athlete_exit_correction_v1(uuid,uuid,uuid,text,text,uuid)','execute') then raise exception 'Private exit write or receipt exposed';end if;
 begin perform public.prepare_former_athlete_exit_ticket_v1(z,z,'graduated');raise exception 'Invalid exit preview accepted';exception when insufficient_privilege then null;end;
 begin perform public.confirm_former_athlete_exit_ticket_v1(z);raise exception 'Invalid exit confirm accepted';exception when insufficient_privilege then null;end;
end $exit_auth$;
reset role;
set local role anon;
do $exit_anon$ declare z uuid:='00000000-0000-0000-0000-000000000000';begin
 begin perform public.prepare_former_athlete_exit_ticket_v1(z,z,'graduated');raise exception 'Anon exit preview accepted';exception when insufficient_privilege then null;end;
 begin perform public.confirm_former_athlete_exit_ticket_v1(z);raise exception 'Anon exit confirm accepted';exception when insufficient_privilege then null;end;
end $exit_anon$;
reset role;
do $exit_empty$ begin
 if exists(select from private.former_athlete_exit_receipts_v1) or exists(select from private.former_athlete_exit_tickets_v1)
 or exists(select from private.former_athlete_exit_corrections_v1) or exists(select from private.grow_up_graduation_source_v1)
 or exists(select from private.grow_up_graduate_credits_v1) then raise exception 'Unexpected exit mutation';end if;
end $exit_empty$;
commit;
