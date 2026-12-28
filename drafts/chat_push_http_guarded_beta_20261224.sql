-- Initial OFF. Beta only. No actual subscriptions, key creation, cron, or external network.
begin;
set local search_path=pg_catalog,public;
set local lock_timeout='5s';
set local statement_timeout='60s';
lock table public.teams,public.team_members,public.athletes,public.parent_links,public.athlete_locations,public.team_locations,private.chat_dispatch_v1,private.chat_dispatch_recipients_v1,private.team_messages_052,private.legacy_chat_readonly_v1 in share row exclusive mode;
do $push_worker_guard$ begin
 if (select count(*)::text||':'||md5(string_agg(component||':'||md5(contract::text),E'\n' order by component collate "C")) from (-- Read only: schema metadata and function digests, effective grants; never reads app rows or returns function bodies.
-- Run with search_path=pg_catalog,public in the SAME transaction on both catalogs.
with rels as (
 select c.*, n.nspname as schema_name, n.nspname||'.'||c.relname as key
 from pg_class c join pg_namespace n on n.oid=c.relnamespace
 where (n.nspname='public' and c.relname in
 ('teams','team_members','athletes','parent_links','team_locations','athlete_locations','chat_rooms','chat_room_members','chat_messages'))
 or (n.nspname='private' and c.relname in ('chat_dispatch_v1','chat_dispatch_recipients_v1','team_messages_052','legacy_chat_readonly_v1','chat_push_config_v1','chat_push_devices_v1','chat_push_tickets_v1','chat_push_worker_control_v1','chat_push_worker_runs_v1'))
), funcs as (
 select p.*, n.nspname as schema_name,
 n.nspname||'.'||p.proname||'('||oidvectortypes(p.proargtypes)||')' as key
 from pg_proc p join pg_namespace n on n.oid=p.pronamespace
 where p.prokind='f' and (
 (n.nspname in ('public','private') and (p.proname ~ '(^.*chat.*_v1$|^team_message.*_052$|^team_poll_access_052$|^is_team_coach$|^is_team_member$)'
 or p.oid in (select tgfoid from pg_trigger where tgrelid in (select oid from rels) and not tgisinternal)))
 or (n.nspname='auth' and p.proname='uid'))
), components as (
 select 'provider:vault.create_secret' as component,jsonb_build_object('owner',pg_get_userbyid(proowner),'definer',prosecdef,'return_type',format_type(prorettype,null),
   'execute',(select jsonb_object_agg(role,has_function_privilege(role,p.oid,'execute')) from (values('postgres'),('anon'),('authenticated'),('service_role')) r(role))) as contract
 from pg_proc p where p.oid='vault.create_secret(text,text,text,uuid)'::regprocedure
 union all
 select 'provider:vault.'||relname,jsonb_build_object('owner',pg_get_userbyid(relowner),'rls',relrowsecurity,
   'select',(select jsonb_object_agg(role,has_table_privilege(role,c.oid,'select')) from (values('postgres'),('anon'),('authenticated'),('service_role')) r(role)))
 from pg_class c where c.oid in ('vault.secrets'::regclass,'vault.decrypted_secrets'::regclass)
 union all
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
     has_table_privilege(role_name,r.oid,'trigger'))) from (values('anon'),('authenticated'),('service_role')) roles(role_name) where role_name<>'service_role' or r.key like 'private.chat_push_%')
 ) from rels r
 union all
 select 'column:'||r.key||'.'||a.attname,jsonb_build_object('type',format_type(a.atttypid,a.atttypmod),
 'null',not a.attnotnull,'default',pg_get_expr(d.adbin,d.adrelid),'generated',a.attgenerated,'identity',a.attidentity,
 'grants',(select jsonb_object_agg(role_name,jsonb_build_array(
   has_column_privilege(role_name,r.oid,a.attnum,'select'),
   has_column_privilege(role_name,r.oid,a.attnum,'insert'),
   has_column_privilege(role_name,r.oid,a.attnum,'update'),
   has_column_privilege(role_name,r.oid,a.attnum,'references'))) from (values('anon'),('authenticated'),('service_role')) roles(role_name) where role_name<>'service_role' or r.key like 'private.chat_push_%'))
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
select component,contract from components order by component collate "C") s) is distinct from '211:546fcc6347429bde325be4fca8a72d95' then raise exception 'Chat push HTTP catalog mismatch: before';end if;
end $push_worker_guard$;
-- Scoped chat web push candidate. Real beta does not yet have push tables or
-- pg_cron/pg_net; do not apply until catalogue/native/Edge/secret gates pass.
-- No historical push, no message body or sender name leaves the database.

create table private.chat_push_config_v1(
 singleton boolean primary key default true check(singleton),
 enabled boolean not null default false,
 vapid_public_key text check(vapid_public_key ~ '^[A-Za-z0-9_-]{87}$')
);
insert into private.chat_push_config_v1(singleton) values(true);
create table private.chat_push_devices_v1(
 id uuid primary key default gen_random_uuid(),
 user_id uuid not null references auth.users(id) on delete cascade,
 session_id uuid not null,
 endpoint text not null unique,
 p256dh text not null check(p256dh ~ '^[A-Za-z0-9_-]{87}$'),
 auth_key text not null check(auth_key ~ '^[A-Za-z0-9_-]{22}$'),
 vapid_key text not null check(vapid_key ~ '^[A-Za-z0-9_-]{87}$'),
 enabled boolean not null default true,
 registration_revision uuid not null default gen_random_uuid(),
 enabled_at timestamptz not null default clock_timestamp(),
 expires_at timestamptz not null default clock_timestamp()+interval '30 days',
 check(length(endpoint) between 32 and 2048),
 check(endpoint ~ '^https://(web[.]push[.]apple[.]com|fcm[.]googleapis[.]com|updates[.]push[.]services[.]mozilla[.]com)/[A-Za-z0-9_~./%-]+$')
);
create index chat_push_devices_owner_v1 on private.chat_push_devices_v1(user_id) where enabled;
create table private.chat_push_tickets_v1(
 id uuid primary key default gen_random_uuid(),
 device_id uuid not null references private.chat_push_devices_v1(id) on delete cascade,
 message_id uuid not null references private.chat_dispatch_v1(id),
 status text not null default 'claimed' check(status in ('claimed','authorized','sent','cancelled')),
 registration_revision uuid,
 created_at timestamptz not null default clock_timestamp(),
 unique(device_id,message_id)
);
create index chat_push_ticket_time_v1 on private.chat_push_tickets_v1(created_at);
create index chat_push_ticket_device_time_v1 on private.chat_push_tickets_v1(device_id,created_at);
alter table private.chat_push_config_v1 enable row level security;
alter table private.chat_push_devices_v1 enable row level security;
alter table private.chat_push_tickets_v1 enable row level security;
revoke all on private.chat_push_config_v1,private.chat_push_devices_v1,private.chat_push_tickets_v1 from public,anon,authenticated,service_role;

create function private.chat_push_session_valid_v1(u uuid,s uuid) returns boolean
language sql stable security invoker set search_path='' as $$
 select exists(select 1 from auth.sessions x where x.id=s and x.user_id=u and (x.not_after is null or x.not_after>now()))
$$;
create function private.chat_push_has_membership_v1(u uuid) returns boolean
language sql stable security invoker set search_path='' as $$
 select exists(select 1 from public.team_members m where m.user_id=u and private.team_message_role_052(m.team_id,u) is not null)
$$;
-- Explicit user gesture is required in the client, along with browser permission.
-- Browser never receives another person's endpoint or encryption keys. Session
-- binding prevents a cached login or bearer from registering after signout.
create function private.chat_push_device_v1(action text,p_endpoint text default null,p_p256dh text default null,p_auth text default null,p_vapid text default null)
returns jsonb language plpgsql security definer set search_path='' as $$
declare actor uuid:=auth.uid(); sid uuid; cfg private.chat_push_config_v1%rowtype; found_device private.chat_push_devices_v1%rowtype;
begin
 begin sid:=(auth.jwt()->>'session_id')::uuid; exception when invalid_text_representation then sid:=null; end;
 if actor is null or sid is null or not private.chat_push_session_valid_v1(actor,sid)
 then raise exception 'Session required' using errcode='42501'; end if;
 if action is null or action not in ('status','enable','disable') then raise exception 'Invalid action' using errcode='22023'; end if;
 select * into cfg from private.chat_push_config_v1 where singleton for update;
 if action='disable' then
  if p_endpoint is null then raise exception 'Device endpoint required' using errcode='22023';end if;
  update private.chat_push_devices_v1 set enabled=false where user_id=actor and session_id=sid and endpoint=p_endpoint;
 elsif action='enable' then
  if not cfg.enabled or cfg.vapid_public_key is null or p_vapid is distinct from cfg.vapid_public_key
   or not private.chat_push_has_membership_v1(actor) then raise exception 'Not ready' using errcode='42501'; end if;
  if p_endpoint is null or p_p256dh is null or p_auth is null or length(p_endpoint)>2048
   or p_endpoint !~ '^https://(web[.]push[.]apple[.]com|fcm[.]googleapis[.]com|updates[.]push[.]services[.]mozilla[.]com)/[A-Za-z0-9_~./%-]+$'
   or p_endpoint ~ '/([.]|[.][.])(/|$)' or p_endpoint ~* '%(00|0a|0d|2e|2f|5c)'
   or p_p256dh !~ '^[A-Za-z0-9_-]{87}$' or p_auth !~ '^[A-Za-z0-9_-]{22}$'
  then raise exception 'Invalid subscription' using errcode='22023'; end if;
  select * into found_device from private.chat_push_devices_v1 where endpoint=p_endpoint for update;
  if found and found_device.user_id<>actor then raise exception 'Subscription unavailable' using errcode='42501'; end if;
  if (select count(*) from private.chat_push_devices_v1 d where d.user_id=actor and d.enabled and d.expires_at>now() and d.endpoint<>p_endpoint)>=3
    or (select count(*) from private.chat_push_devices_v1 d where d.user_id=actor and d.endpoint<>p_endpoint)>=10
    or (select count(*) from private.chat_push_devices_v1 d where d.endpoint<>p_endpoint)>=1000
  then raise exception 'Device limit reached' using errcode='54000'; end if;
  -- A repeat of the exact same request is idempotent; changing session or key
  -- resets the eligibility start so no prior chat messages are pushed.
  insert into private.chat_push_devices_v1(user_id,session_id,endpoint,p256dh,auth_key,vapid_key)
  values(actor,sid,p_endpoint,p_p256dh,p_auth,p_vapid)
  on conflict(endpoint) do update set session_id=excluded.session_id,p256dh=excluded.p256dh,
   auth_key=excluded.auth_key,vapid_key=excluded.vapid_key,enabled=true,expires_at=excluded.expires_at,
   enabled_at=case when chat_push_devices_v1.enabled and chat_push_devices_v1.expires_at>now() and
    (chat_push_devices_v1.session_id,chat_push_devices_v1.p256dh,chat_push_devices_v1.auth_key,chat_push_devices_v1.vapid_key)=
    (excluded.session_id,excluded.p256dh,excluded.auth_key,excluded.vapid_key)
   then chat_push_devices_v1.enabled_at else excluded.enabled_at end,
   registration_revision=case when chat_push_devices_v1.enabled and chat_push_devices_v1.expires_at>now()
    and (chat_push_devices_v1.session_id,chat_push_devices_v1.p256dh,chat_push_devices_v1.auth_key,chat_push_devices_v1.vapid_key)=
    (excluded.session_id,excluded.p256dh,excluded.auth_key,excluded.vapid_key)
    then chat_push_devices_v1.registration_revision else excluded.registration_revision end;
 end if;
 return jsonb_build_object('ready',cfg.enabled and cfg.vapid_public_key is not null and private.chat_push_has_membership_v1(actor),
  'public_key',case when cfg.enabled then cfg.vapid_public_key else null end,
  'enabled',exists(select 1 from private.chat_push_devices_v1 d where d.user_id=actor and d.session_id=sid and d.enabled
   and d.expires_at>now() and d.vapid_key=cfg.vapid_public_key and d.endpoint=p_endpoint));
end $$;
-- Recheck the exact scoped recipient snapshot, revocation, sender, read state,
-- and current campus/role at both claim and authorization. No legacy chat.
create function private.chat_push_eligible_v1(device uuid,msg uuid) returns boolean
language sql stable security invoker set search_path='' as $$
 select exists(select 1 from private.chat_push_devices_v1 s
 join private.chat_push_config_v1 c on c.singleton and c.enabled and c.vapid_public_key=s.vapid_key
 join private.chat_dispatch_recipients_v1 r on r.user_id=s.user_id and r.message_id=msg and r.read_at is null
 join private.chat_dispatch_v1 d on d.id=r.message_id
 left join private.chat_dispatch_v1 thread on thread.id=d.reply_to and thread.team_id=d.team_id
 cross join lateral(select private.team_message_role_052(d.team_id,s.user_id) kind) a
 where s.id=device and s.enabled and s.expires_at>now() and private.chat_push_session_valid_v1(s.user_id,s.session_id)
 and d.author_id<>s.user_id and d.withdrawn_at is null
 and d.created_at>=s.enabled_at and d.created_at>=now()-interval '24 hours' and d.created_at<=now()
 and a.kind is not null and r.role=a.kind
 and ((d.scope<>'group_reply' and a.kind=private.chat_dispatch_target_v1(d.team_id,d.scope,d.subject,s.user_id))
 or (d.scope='group_reply' and thread.discussion and thread.withdrawn_at is null and
 ((a.kind='coach' and thread.author_id=s.user_id)
 or (a.kind in ('athlete','parent') and a.kind=private.chat_dispatch_target_v1(thread.team_id,thread.scope,thread.subject,s.user_id))))))
$$;
-- Bound claims to 10 per invocation, 500 per rolling day and 5000 per
-- rolling month. At most one per device per minute. These limits are not
-- billing guarantees; worker scheduling also must remain inside free quota.
create function public.claim_chat_push_v1(p_limit integer default 10)
returns table(ticket_id uuid) language plpgsql security definer set search_path='' as $$
declare max_jobs integer; cfg private.chat_push_config_v1%rowtype;
begin
 select * into cfg from private.chat_push_config_v1 where singleton for update;
 if not cfg.enabled or cfg.vapid_public_key is null then return;end if;
 -- Keep rolling delivery caps and deduplication intact: prune only after the
 -- full 30-day accounting window. Never remove a device with a recent ticket.
 delete from private.chat_push_tickets_v1 where created_at<now()-interval '30 days';
 delete from private.chat_push_devices_v1 s where s.expires_at<now()-interval '30 days'
  and not exists(select from private.chat_push_tickets_v1 z where z.device_id=s.id);
 select greatest(0,least(least(greatest(coalesce(p_limit,1),1),10),
  500-count(*) filter(where created_at>=now()-interval '1 day'),5000-count(*)))::int
 into max_jobs from private.chat_push_tickets_v1 where created_at>=now()-interval '30 days';
 if max_jobs=0 then return;end if;
 return query with candidates as (
 select s.id device_id, incoming.message_id from private.chat_push_devices_v1 s
 cross join lateral(
  select r.message_id from private.chat_dispatch_recipients_v1 r
  join private.chat_dispatch_v1 d on d.id=r.message_id
  where r.user_id=s.user_id and r.read_at is null and d.created_at>=greatest(s.enabled_at,now()-interval '24 hours')
  and not exists(select 1 from private.chat_push_tickets_v1 z where z.device_id=s.id and z.message_id=r.message_id)
  and private.chat_push_eligible_v1(s.id,r.message_id)
  order by d.created_at desc,r.message_id limit 1
 ) incoming
 where s.enabled and s.expires_at>now()
 and not exists(select 1 from private.chat_push_tickets_v1 z where z.device_id=s.id and z.created_at>=now()-interval '1 minute')
 order by s.id limit max_jobs
 ), inserted as (
  insert into private.chat_push_tickets_v1(device_id,message_id) select device_id,message_id from candidates
  on conflict(device_id,message_id) do nothing returning id
 ) select id from inserted;
end $$;
-- The ticket is atomically consumed before leaving the DB. No external
-- send may be retried on a lost ACK. An expired/withdrawn/read ticket is cancelled.
create function public.authorize_chat_push_v1(p_ticket uuid)
returns jsonb language plpgsql security definer set search_path='' as $$
declare job private.chat_push_tickets_v1%rowtype; sub private.chat_push_devices_v1%rowtype;
begin
 select * into job from private.chat_push_tickets_v1 where id=p_ticket and status='claimed' for update;
 if not found then return null;end if;
 if job.created_at<now()-interval '2 minutes' or not private.chat_push_eligible_v1(job.device_id,job.message_id) then
  update private.chat_push_tickets_v1 set status='cancelled' where id=p_ticket;return null;end if;
 -- Re-read exact device after validation; lock until authorization commits.
 select * into sub from private.chat_push_devices_v1 where id=job.device_id for share;
 if not found or not private.chat_push_eligible_v1(job.device_id,job.message_id) then
  update private.chat_push_tickets_v1 set status='cancelled' where id=p_ticket;return null;end if;
 update private.chat_push_tickets_v1 set status='authorized',registration_revision=sub.registration_revision where id=p_ticket;
 return jsonb_build_object('endpoint',sub.endpoint,'p256dh',sub.p256dh,'auth',sub.auth_key,'vapid_key',sub.vapid_key);
end $$;
create function public.finish_chat_push_v1(p_ticket uuid,p_sent boolean,p_expired boolean default false)
returns boolean language plpgsql security definer set search_path='' as $$
declare device uuid; revision uuid;
begin
 if p_sent is null or p_expired is null or (p_sent and p_expired) then return false;end if;
 update private.chat_push_tickets_v1 set status=case when p_sent then 'sent' else 'cancelled' end
 where id=p_ticket and status='authorized' returning device_id,registration_revision into device,revision;
 if not found then return false;end if;
 -- Only invalidate the exact registration that the provider rejected.
 -- Never turn off a freshly re-enrolled device because of a stale response.
 if p_expired then update private.chat_push_devices_v1 set enabled=false
  where id=device and registration_revision=revision;end if;
 return true;
end $$;
revoke all on function private.chat_push_session_valid_v1(uuid,uuid),private.chat_push_has_membership_v1(uuid),
 private.chat_push_eligible_v1(uuid,uuid),private.chat_push_device_v1(text,text,text,text,text),
 public.claim_chat_push_v1(integer),public.authorize_chat_push_v1(uuid),public.finish_chat_push_v1(uuid,boolean,boolean)
 from public,anon,authenticated,service_role;
grant execute on function private.chat_push_device_v1(text,text,text,text,text) to authenticated;
grant execute on function public.claim_chat_push_v1(integer),public.authorize_chat_push_v1(uuid),public.finish_chat_push_v1(uuid,boolean,boolean) to service_role;
create function public.chat_push_device_v1(action text,p_endpoint text default null,p_p256dh text default null,p_auth text default null,p_vapid text default null)
returns jsonb language sql security invoker set search_path='' as $$select private.chat_push_device_v1(action,p_endpoint,p_p256dh,p_auth,p_vapid)$$;
revoke all on function public.chat_push_device_v1(text,text,text,text,text) from public,anon,authenticated,service_role;
grant execute on function public.chat_push_device_v1(text,text,text,text,text) to authenticated;

-- Alternative synchronous HTTP candidate. pg_net grants could not be safely
-- withdrawn on the older beta provider; that migration rolled back in full.
-- No request queue. A short-lived one-use nonce is signed inside the DB;
-- both the signing secret and VAPID private key live in Vault.

create table private.chat_push_worker_control_v1(
 singleton boolean primary key default true check(singleton),
 scheduler_enabled boolean not null default false,
 bootstrap_requested boolean not null default false,
 gateway_anon_jwt text,
 vault_key_id uuid,
 worker_auth_vault_id uuid,
 check(gateway_anon_jwt is null or (length(gateway_anon_jwt) between 80 and 4096 and gateway_anon_jwt ~ '^[A-Za-z0-9_-]+[.][A-Za-z0-9_-]+[.][A-Za-z0-9_-]+$'))
);
insert into private.chat_push_worker_control_v1(singleton) values(true);
create table private.chat_push_worker_runs_v1(
 id uuid primary key default gen_random_uuid(),
 token_hash bytea not null unique check(octet_length(token_hash)=32),
 mode text not null check(mode in ('bootstrap','deliver','probe')),
 http_status integer check(http_status between 100 and 599),
 created_at timestamptz not null default clock_timestamp(),
 consumed_at timestamptz,
 finished_at timestamptz
);
create index chat_push_worker_runs_time_v1 on private.chat_push_worker_runs_v1(created_at);
alter table private.chat_push_worker_control_v1 enable row level security;
alter table private.chat_push_worker_runs_v1 enable row level security;
revoke all on private.chat_push_worker_control_v1,private.chat_push_worker_runs_v1 from public,anon,authenticated,service_role;

-- Check identical eligibility and dedupe logic to the claim RPC without
-- consuming rows. The bounded rolling accounting prevents idle invocations
-- when daily/monthly caps are exhausted.
create function private.chat_push_work_pending_v1() returns boolean
language sql stable security invoker set search_path='' as $$
 select exists(select 1 from private.chat_push_config_v1 where singleton and enabled and vapid_public_key is not null)
 and (select count(*) from private.chat_push_tickets_v1 where created_at>=now()-interval '1 day')<500
 and (select count(*) from private.chat_push_tickets_v1 where created_at>=now()-interval '30 days')<5000
 and exists(
  select 1 from private.chat_push_devices_v1 s
  join private.chat_dispatch_recipients_v1 r on r.user_id=s.user_id and r.read_at is null
  join private.chat_dispatch_v1 d on d.id=r.message_id
  where s.enabled and s.expires_at>now() and d.created_at>=greatest(s.enabled_at,now()-interval '24 hours')
  and not exists(select 1 from private.chat_push_tickets_v1 z where z.device_id=s.id and z.message_id=r.message_id)
  and not exists(select 1 from private.chat_push_tickets_v1 z where z.device_id=s.id and z.created_at>=now()-interval '1 minute')
  and private.chat_push_eligible_v1(s.id,r.message_id))
$$;
-- Operator-only initial signing key generation. Never return the key or
-- automatically rotate an existing key; a disabled config is required.
create function private.chat_push_init_http_auth_v1() returns boolean
language plpgsql security definer set search_path='' as $$
declare ctl private.chat_push_worker_control_v1%rowtype;secret_id uuid;
begin
 select * into ctl from private.chat_push_worker_control_v1 where singleton for update;
 if ctl.worker_auth_vault_id is not null then return true;end if;
 if exists(select from private.chat_push_config_v1 where enabled)
 or exists(select from vault.secrets where name='sakura_chat_push_v1_scheduler_auth') then return false;end if;
 secret_id:=vault.create_secret(encode(extensions.gen_random_bytes(32),'hex'),'sakura_chat_push_v1_scheduler_auth','SAKURA ONE beta scheduler signing secret');
 if secret_id is null then raise exception 'Worker auth storage failed';end if;
 update private.chat_push_worker_control_v1 set worker_auth_vault_id=secret_id where singleton;
 return true;
end $$;
-- HMAC truncation to 128 bits: 128-bit random nonce + 128-bit tag = 64 hex
-- characters (same worker input contract). Authenticate intended mode and
-- minute window. No plaintext durable secret or token leaves this RPC.
create function private.chat_push_http_tag_v1(seed text,epoch_min bigint,mode_name text,secret text)
returns text language sql immutable security invoker set search_path='' as $$
 select left(encode(extensions.hmac('sakura-chat-v1:'||seed||':'||epoch_min::text||':'||mode_name,secret,'sha256'),'hex'),32)
$$;
-- NO WRITES OR ROW LOCKS HERE: synchronous HTTP calls the Edge worker,
-- which must be able to consume the signed nonce in an independent DB txn.
create function private.chat_push_issue_http_v1(p_probe boolean default false)
returns text language plpgsql security definer set search_path='' as $$
declare ctl private.chat_push_worker_control_v1%rowtype;cfg private.chat_push_config_v1%rowtype;mode_name text;seed text;secret text;epoch_min bigint;
begin
 if p_probe is null then return null;end if;
 select * into ctl from private.chat_push_worker_control_v1 where singleton;
 select * into cfg from private.chat_push_config_v1 where singleton;
 if ctl.worker_auth_vault_id is null
 or exists(select from private.chat_push_worker_runs_v1 where created_at>=now()-interval '1 minute')
 or (select count(*) from private.chat_push_worker_runs_v1 where created_at>=now()-interval '30 days')>=5000 then return null;end if;
 if p_probe and not cfg.enabled then mode_name:='probe';
 elsif not ctl.scheduler_enabled then return null;
 elsif ctl.bootstrap_requested and not cfg.enabled and cfg.vapid_public_key is null and ctl.vault_key_id is null then
  if (select count(*) from private.chat_push_worker_runs_v1 where mode='bootstrap' and created_at>=now()-interval '1 day')>=3 then return null;end if;
  mode_name:='bootstrap';
 elsif cfg.enabled and ctl.vault_key_id is not null and private.chat_push_work_pending_v1() then mode_name:='deliver';
 else return null;end if;
 select decrypted_secret into secret from vault.decrypted_secrets where id=ctl.worker_auth_vault_id and name='sakura_chat_push_v1_scheduler_auth';
 if secret is null or secret !~ '^[0-9a-f]{64}$' then return null;end if;
 seed:=encode(extensions.gen_random_bytes(16),'hex');epoch_min:=floor(extract(epoch from clock_timestamp())/60)::bigint;
 return seed||private.chat_push_http_tag_v1(seed,epoch_min,mode_name,secret);
end $$;
-- Recheck current provider/role gates, HMAC, minute and rolling caps, and
-- atomically consume via a unique token hash. Invalid tokens do not insert.
create function public.take_chat_push_worker_v1(p_nonce text) returns jsonb
language plpgsql security definer set search_path='' as $$
declare ctl private.chat_push_worker_control_v1%rowtype;cfg private.chat_push_config_v1%rowtype;mode_name text;candidate text;signing_secret text;secret text;epoch_min bigint;found_id uuid;offset_min int;tag text;
begin
 if p_nonce is null or p_nonce !~ '^[0-9a-f]{64}$' then return null;end if;
 select * into ctl from private.chat_push_worker_control_v1 where singleton for update;
 select * into cfg from private.chat_push_config_v1 where singleton;
 if ctl.worker_auth_vault_id is null then return null;end if;
 select decrypted_secret into signing_secret from vault.decrypted_secrets where id=ctl.worker_auth_vault_id and name='sakura_chat_push_v1_scheduler_auth';
 if signing_secret is null or signing_secret !~ '^[0-9a-f]{64}$' then return null;end if;
 epoch_min:=floor(extract(epoch from clock_timestamp())/60)::bigint;
 foreach candidate in array array['probe','bootstrap','deliver'] loop
  for offset_min in 0..1 loop
   tag:=private.chat_push_http_tag_v1(left(p_nonce,32),epoch_min-offset_min,candidate,signing_secret);
   -- Compare fixed-size digests, not attacker-controlled prefix against tag.
   if extensions.digest(tag,'sha256')=extensions.digest(right(p_nonce,32),'sha256') then mode_name:=candidate;end if;
  end loop;
 end loop;
 if mode_name is null
 or exists(select from private.chat_push_worker_runs_v1 where token_hash=extensions.digest(p_nonce,'sha256') or created_at>=now()-interval '1 minute')
 or (select count(*) from private.chat_push_worker_runs_v1 where created_at>=now()-interval '30 days')>=5000
 then return null;end if;
 if mode_name='probe' and not cfg.enabled then null;
 elsif not ctl.scheduler_enabled then return null;
 elsif mode_name='bootstrap' and ctl.bootstrap_requested and not cfg.enabled and ctl.vault_key_id is null and cfg.vapid_public_key is null then
  if (select count(*) from private.chat_push_worker_runs_v1 where mode='bootstrap' and created_at>=now()-interval '1 day')>=3 then return null;end if;
 elsif mode_name='deliver' and cfg.enabled and ctl.vault_key_id is not null and cfg.vapid_public_key is not null and private.chat_push_work_pending_v1() then
  select decrypted_secret into secret from vault.decrypted_secrets where id=ctl.vault_key_id and name='sakura_chat_push_v1_vapid';
  if secret is null or secret !~ '^[A-Za-z0-9_-]{43}$' then return null;end if;
 else return null;end if;
 delete from private.chat_push_worker_runs_v1 where created_at<now()-interval '30 days';
 insert into private.chat_push_worker_runs_v1(token_hash,mode,consumed_at)
 values(extensions.digest(p_nonce,'sha256'),mode_name,clock_timestamp()) on conflict(token_hash) do nothing returning id into found_id;
 if found_id is null then return null;end if;
 if mode_name in ('probe','bootstrap') then return jsonb_build_object('mode',mode_name);end if;
 return jsonb_build_object('mode','deliver','publicKey',cfg.vapid_public_key,'privateKey',secret);
end $$;
-- First keypair only. A lost response is not retried or rotated; subsequent
-- cron ticks see the saved public key and cannot bootstrap again.
create function public.save_chat_push_vapid_v1(p_nonce text,p_public text,p_private text) returns boolean
language plpgsql security definer set search_path='' as $$
declare ctl private.chat_push_worker_control_v1%rowtype;cfg private.chat_push_config_v1%rowtype;job private.chat_push_worker_runs_v1%rowtype;secret_id uuid;
begin
 if p_nonce is null or p_nonce !~ '^[0-9a-f]{64}$' or p_public is null or p_public !~ '^[A-Za-z0-9_-]{87}$'
 or p_private is null or p_private !~ '^[A-Za-z0-9_-]{43}$' then return false;end if;
 select * into ctl from private.chat_push_worker_control_v1 where singleton for update;
 select * into cfg from private.chat_push_config_v1 where singleton for update;
 if not ctl.scheduler_enabled or not ctl.bootstrap_requested or ctl.vault_key_id is not null
 or cfg.enabled or cfg.vapid_public_key is not null then return false;end if;
 select * into job from private.chat_push_worker_runs_v1 where token_hash=extensions.digest(p_nonce,'sha256')
 and mode='bootstrap' and consumed_at is not null and finished_at is null and created_at>=clock_timestamp()-interval '90 seconds' for update;
 if not found then return false;end if;
 -- No automatic replacement or visibility of any existing Vault secret.
 if exists(select from vault.secrets where name='sakura_chat_push_v1_vapid') then return false;end if;
 secret_id:=vault.create_secret(p_private,'sakura_chat_push_v1_vapid','SAKURA ONE beta chat web push private key');
 if secret_id is null then raise exception 'Push key storage failed';end if;
 update private.chat_push_worker_control_v1 set vault_key_id=secret_id,bootstrap_requested=false where singleton;
 update private.chat_push_config_v1 set vapid_public_key=p_public where singleton;
 update private.chat_push_worker_runs_v1 set finished_at=clock_timestamp() where id=job.id;
 return true;
end $$;
revoke all on function private.chat_push_work_pending_v1(),private.chat_push_init_http_auth_v1(),private.chat_push_http_tag_v1(text,bigint,text,text),private.chat_push_issue_http_v1(boolean),
 public.take_chat_push_worker_v1(text),public.save_chat_push_vapid_v1(text,text,text) from public,anon,authenticated,service_role;
grant execute on function public.take_chat_push_worker_v1(text),public.save_chat_push_vapid_v1(text,text,text) to service_role;

-- Beta-only: fresh http1.6/pg_cron1.6.4 only, no pg_net or request queue.
-- Never widen access or change existing extension objects.
do $provider_before$ begin
 if exists(select from pg_extension where extname in ('http','pg_net','pg_cron'))
 or exists(select from pg_namespace where nspname in ('net','cron'))
 or not exists(select from pg_available_extension_versions where name='http' and version='1.6')
 or not exists(select from pg_available_extension_versions where name='pg_cron' and version='1.6.4')
 then raise exception 'Push HTTP provider mismatch: before';end if;
end $provider_before$;
create extension http with schema extensions version '1.6';
create extension pg_cron with schema pg_catalog version '1.6.4';
-- Only the newly installed, extension-owned HTTP routines, not all existing
-- functions in extensions (which include unrelated crypto).
do $privileges$ declare r record;begin
 for r in
  select n.nspname,p.proname,pg_get_function_identity_arguments(p.oid) args from pg_proc p join pg_namespace n on n.oid=p.pronamespace
  join pg_depend d on d.classid='pg_proc'::regclass and d.objid=p.oid and d.deptype='e'
  join pg_extension e on d.refclassid='pg_extension'::regclass and d.refobjid=e.oid and e.extname='http'
 loop
  execute format('revoke all on function %I.%I(%s) from public,anon,authenticated,service_role',r.nspname,r.proname,r.args);
  execute format('grant execute on function %I.%I(%s) to postgres',r.nspname,r.proname,r.args);
 end loop;
end $privileges$;
revoke all on schema cron from public,anon,authenticated,service_role;
revoke all on all tables in schema cron from public,anon,authenticated,service_role;
revoke all on all sequences in schema cron from public,anon,authenticated,service_role;
revoke all on all functions in schema cron from public,anon,authenticated,service_role;
grant usage on schema cron to postgres;
grant all privileges on all tables in schema cron to postgres;
grant execute on function cron.schedule(text,text,text) to postgres;
do $provider_after$ declare blocked text;begin
 if to_regprocedure('extensions.http(extensions.http_request)') is null
 or to_regprocedure('extensions.http_set_curlopt(character varying,character varying)') is null
 or to_regprocedure('extensions.http_reset_curlopt()') is null
 or to_regprocedure('extensions.http_header(character varying,character varying)') is null
 or to_regprocedure('cron.schedule(text,text,text)') is null
 then raise exception 'Push HTTP provider mismatch: required API';end if;
 select string_agg(p.proname||':'||role_name,',' order by p.proname,role_name) into blocked
 from pg_proc p join pg_depend d on d.classid='pg_proc'::regclass and d.objid=p.oid and d.deptype='e'
 join pg_extension e on d.refclassid='pg_extension'::regclass and d.refobjid=e.oid and e.extname='http'
 cross join (values('anon'),('authenticated'),('service_role')) r(role_name)
 where has_function_privilege(role_name,p.oid,'execute');
 if blocked is not null then raise exception 'Push HTTP provider mismatch: browser grants %',left(blocked,350);end if;
 if not has_function_privilege('postgres','extensions.http(extensions.http_request)','execute')
 or not has_function_privilege('postgres','extensions.http_set_curlopt(character varying,character varying)','execute')
 or not has_function_privilege('postgres','extensions.http_reset_curlopt()','execute')
 or not has_function_privilege('postgres','extensions.http_header(character varying,character varying)','execute')
 or not has_function_privilege('postgres','cron.schedule(text,text,text)','execute')
 then raise exception 'Push HTTP provider mismatch: operator grants';end if;
 if exists(select from (values('anon'),('authenticated'),('service_role')) r(role_name)
 where has_schema_privilege(role_name,'cron','USAGE') or has_function_privilege(role_name,'cron.schedule(text,text,text)','execute'))
 then raise exception 'Push HTTP provider mismatch: cron grants';end if;
 if exists(select from cron.job) then raise exception 'Unexpected existing scheduler activity';end if;
end $provider_after$;

-- Alternative scheduler; install only after verified fresh http extension
-- and exact function ACL. No persistent HTTP queue and no held row lock.

create function private.chat_push_schedule_http_v1(p_probe boolean default false) returns integer
language plpgsql security definer set search_path='' as $$
declare ctl private.chat_push_worker_control_v1%rowtype;nonce text;key_payload jsonb;key_segment text;status_code int;
begin
 select * into ctl from private.chat_push_worker_control_v1 where singleton;
 if ctl.gateway_anon_jwt is null then return null;end if;
 begin
  key_segment:=translate(split_part(ctl.gateway_anon_jwt,'.',2),'-_','+/');
  key_payload:=convert_from(decode(key_segment||repeat('=',(4-length(key_segment)%4)%4),'base64'),'UTF8')::jsonb;
 exception when others then return null;end;
 if key_payload->>'role' is distinct from 'anon' or key_payload->>'ref' is distinct from 'ueyiqauadzsghsvwchhj' then return null;end if;
 nonce:=private.chat_push_issue_http_v1(p_probe);
 if nonce is null then return null;end if;
 -- Dedicated cron session; do not reset CURL state in unrelated sessions.
 -- No browser role is granted this fixed endpoint RPC. Use only the public
 -- anon gateway JWT and minute-bound nonce, never a service/Vault secret.
 begin
  perform extensions.http_reset_curlopt();
  if not extensions.http_set_curlopt('CURLOPT_TIMEOUT_MS','50000') then return null;end if;
  if not extensions.http_set_curlopt('CURLOPT_CONNECTTIMEOUT','5') then
   perform extensions.http_reset_curlopt();return null;end if;
  if not extensions.http_set_curlopt('CURLOPT_SSL_VERIFYHOST','2') or not extensions.http_set_curlopt('CURLOPT_SSL_VERIFYPEER','1') then
   perform extensions.http_reset_curlopt();return null;end if;
  -- pgsql-http 1.6 follows redirects for non-HEAD methods, but explicitly
  -- excludes HEAD. HEAD with one-time signed header keeps worker traffic
  -- fixed to the exact project endpoint and returns status only.
  select r.status into status_code from extensions.http((
    'HEAD','https://ueyiqauadzsghsvwchhj.supabase.co/functions/v1/chat-push-v1',
    array[extensions.http_header('Authorization','Bearer '||ctl.gateway_anon_jwt),
          extensions.http_header('X-Sakura-Worker-Nonce',nonce)],
    null,null)::extensions.http_request) r;
  perform extensions.http_reset_curlopt();
 exception when others then
  perform extensions.http_reset_curlopt();return null;
 end;
 if status_code between 100 and 599 then
  update private.chat_push_worker_runs_v1 set http_status=status_code where token_hash=extensions.digest(nonce,'sha256') and consumed_at is not null;
  return status_code;
 end if;
 return null;
end $$;
revoke all on function private.chat_push_schedule_http_v1(boolean) from public,anon,authenticated,service_role;

do $push_worker_guard$ begin
 if (select count(*)::text||':'||md5(string_agg(component||':'||md5(contract::text),E'\n' order by component collate "C")) from (-- Read only: schema metadata and function digests, effective grants; never reads app rows or returns function bodies.
-- Run with search_path=pg_catalog,public in the SAME transaction on both catalogs.
with rels as (
 select c.*, n.nspname as schema_name, n.nspname||'.'||c.relname as key
 from pg_class c join pg_namespace n on n.oid=c.relnamespace
 where (n.nspname='public' and c.relname in
 ('teams','team_members','athletes','parent_links','team_locations','athlete_locations','chat_rooms','chat_room_members','chat_messages'))
 or (n.nspname='private' and c.relname in ('chat_dispatch_v1','chat_dispatch_recipients_v1','team_messages_052','legacy_chat_readonly_v1','chat_push_config_v1','chat_push_devices_v1','chat_push_tickets_v1','chat_push_worker_control_v1','chat_push_worker_runs_v1'))
), funcs as (
 select p.*, n.nspname as schema_name,
 n.nspname||'.'||p.proname||'('||oidvectortypes(p.proargtypes)||')' as key
 from pg_proc p join pg_namespace n on n.oid=p.pronamespace
 where p.prokind='f' and (
 (n.nspname in ('public','private') and (p.proname ~ '(^.*chat.*_v1$|^team_message.*_052$|^team_poll_access_052$|^is_team_coach$|^is_team_member$)'
 or p.oid in (select tgfoid from pg_trigger where tgrelid in (select oid from rels) and not tgisinternal)))
 or (n.nspname='auth' and p.proname='uid'))
), components as (
 select 'provider:vault.create_secret' as component,jsonb_build_object('owner',pg_get_userbyid(proowner),'definer',prosecdef,'return_type',format_type(prorettype,null),
   'execute',(select jsonb_object_agg(role,has_function_privilege(role,p.oid,'execute')) from (values('postgres'),('anon'),('authenticated'),('service_role')) r(role))) as contract
 from pg_proc p where p.oid='vault.create_secret(text,text,text,uuid)'::regprocedure
 union all
 select 'provider:vault.'||relname,jsonb_build_object('owner',pg_get_userbyid(relowner),'rls',relrowsecurity,
   'select',(select jsonb_object_agg(role,has_table_privilege(role,c.oid,'select')) from (values('postgres'),('anon'),('authenticated'),('service_role')) r(role)))
 from pg_class c where c.oid in ('vault.secrets'::regclass,'vault.decrypted_secrets'::regclass)
 union all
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
     has_table_privilege(role_name,r.oid,'trigger'))) from (values('anon'),('authenticated'),('service_role')) roles(role_name) where role_name<>'service_role' or r.key like 'private.chat_push_%')
 ) from rels r
 union all
 select 'column:'||r.key||'.'||a.attname,jsonb_build_object('type',format_type(a.atttypid,a.atttypmod),
 'null',not a.attnotnull,'default',pg_get_expr(d.adbin,d.adrelid),'generated',a.attgenerated,'identity',a.attidentity,
 'grants',(select jsonb_object_agg(role_name,jsonb_build_array(
   has_column_privilege(role_name,r.oid,a.attnum,'select'),
   has_column_privilege(role_name,r.oid,a.attnum,'insert'),
   has_column_privilege(role_name,r.oid,a.attnum,'update'),
   has_column_privilege(role_name,r.oid,a.attnum,'references'))) from (values('anon'),('authenticated'),('service_role')) roles(role_name) where role_name<>'service_role' or r.key like 'private.chat_push_%'))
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
select component,contract from components order by component collate "C") s) is distinct from '300:88fdb391226ccc5c40c17e632346f9c3' then raise exception 'Chat push HTTP catalog mismatch: after';end if;
end $push_worker_guard$;

do $owner$ begin
 if (select count(*) from private.chat_push_config_v1 where not enabled and vapid_public_key is null)<>1
 or (select count(*) from private.chat_push_worker_control_v1 where not scheduler_enabled and not bootstrap_requested and vault_key_id is null and worker_auth_vault_id is null and gateway_anon_jwt is null)<>1
 or exists(select from private.chat_push_devices_v1) or exists(select from private.chat_push_tickets_v1)
 or exists(select from private.chat_push_worker_runs_v1) then raise exception 'Unexpected push activation';end if;
 if exists(select from auth.sessions where id='00000000-0000-0000-0000-000000000000'::uuid or user_id='00000000-0000-0000-0000-000000000000'::uuid) then raise exception 'Synthetic actor collision';end if;
 if exists(select from vault.secrets where name in ('sakura_chat_push_v1_vapid','sakura_chat_push_v1_scheduler_auth')) then raise exception 'Existing key collision';end if;
end $owner$;
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000000',true);
select set_config('request.jwt.claims','{"sub":"00000000-0000-0000-0000-000000000000","session_id":"00000000-0000-0000-0000-000000000000","role":"authenticated"}',true);
do $auth$ begin
 if current_user<>'authenticated' or not row_security_active('private.chat_push_devices_v1'::regclass) or not row_security_active('private.chat_push_tickets_v1'::regclass)
 or not row_security_active('private.chat_push_worker_runs_v1'::regclass) or not row_security_active('private.chat_push_worker_control_v1'::regclass) then raise exception 'Push RLS inactive';end if;
 begin perform public.chat_push_device_v1('status');raise exception 'Invalid session accepted';exception when insufficient_privilege then null;end;
 begin perform public.claim_chat_push_v1(1);raise exception 'Authenticated claim accepted';exception when insufficient_privilege then null;end;
 begin perform public.take_chat_push_worker_v1(repeat('0',64));raise exception 'Authenticated nonce accepted';exception when insufficient_privilege then null;end;
 if has_table_privilege(current_user,'private.chat_push_devices_v1','select') or has_table_privilege(current_user,'private.chat_push_worker_runs_v1','select')
 or has_function_privilege(current_user,'private.chat_push_issue_http_v1(boolean)','execute') or has_function_privilege(current_user,'private.chat_push_schedule_http_v1(boolean)','execute') then raise exception 'Private subscriptions or nonce exposed';end if;
end $auth$;
reset role;
set local role anon;
do $anon$ begin
 begin perform public.chat_push_device_v1('status');raise exception 'Anon status accepted';exception when insufficient_privilege then null;end;
 begin perform public.claim_chat_push_v1(1);raise exception 'Anon claim accepted';exception when insufficient_privilege then null;end;
 begin perform public.take_chat_push_worker_v1(repeat('0',64));raise exception 'Anonymous nonce accepted';exception when insufficient_privilege then null;end;
end $anon$;
reset role;
set local role service_role;
do $service$ begin
 if exists(select from public.claim_chat_push_v1(1)) or public.take_chat_push_worker_v1(repeat('0',64)) is not null then raise exception 'Disabled worker returned data';end if;
 if has_table_privilege(current_user,'private.chat_push_devices_v1','select') or has_table_privilege(current_user,'private.chat_push_worker_runs_v1','select')
 or has_function_privilege(current_user,'private.chat_push_issue_http_v1(boolean)','execute') or has_function_privilege(current_user,'private.chat_push_schedule_http_v1(boolean)','execute') then raise exception 'Direct service access exposed';end if;
end $service$;
reset role;
commit;
