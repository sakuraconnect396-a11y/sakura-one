-- Provider-independent external scheduler (Cloudflare Workers Free candidate).
-- All signing credentials stay with the scheduler; only its P256 public
-- point and key revision are stored here. VAPID private key stays in Vault.
begin;
create table private.chat_push_external_control_v1(
 singleton boolean primary key default true check(singleton),
 scheduler_enabled boolean not null default false,
 bootstrap_requested boolean not null default false,
 probe_requested boolean not null default false,
 signing_x text check(signing_x ~ '^[A-Za-z0-9_-]{43}$'),
 signing_y text check(signing_y ~ '^[A-Za-z0-9_-]{43}$'),
 signing_revision uuid,
 last_tick_minute bigint,
 vault_key_id uuid,
 check((signing_x is null and signing_y is null and signing_revision is null)
    or (signing_x is not null and signing_y is not null and signing_revision is not null))
);
insert into private.chat_push_external_control_v1(singleton) values(true);
create table private.chat_push_external_runs_v1(
 id uuid primary key default gen_random_uuid(),
 token_hash bytea not null unique check(octet_length(token_hash)=32),
 signing_revision uuid not null,
 mode text not null check(mode in ('probe','bootstrap','deliver')),
 created_at timestamptz not null default clock_timestamp(),
 finished_at timestamptz
);
create index chat_push_external_runs_time_v1 on private.chat_push_external_runs_v1(created_at);
alter table private.chat_push_external_control_v1 enable row level security;
alter table private.chat_push_external_runs_v1 enable row level security;
revoke all on private.chat_push_external_control_v1,private.chat_push_external_runs_v1 from public,anon,authenticated,service_role;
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

-- Server service role only. A public point/revision, never VAPID private or
-- user data. The Edge adapter verifies the signature before calling take.
create function public.chat_push_external_key_v1() returns jsonb
language sql stable security definer set search_path='' as $$
 select case when signing_revision is null then null else jsonb_build_object('x',signing_x,'y',signing_y,'revision',signing_revision) end
 from private.chat_push_external_control_v1 where singleton
$$;
-- Current revision, timestamp, purpose, one-use and rolling caps are rechecked
-- in the DB; the trusted Edge service role is the sole caller after signature
-- verification. Unsigned browser requests cannot reach this RPC. An idle
-- scheduled request never consumes a ticket or returns a private VAPID key.
-- A single monotonic minute marker also blocks idle nonce replay without
-- keeping a history of 44,640 idle rows per month.
create function public.take_chat_push_external_v1(p_revision uuid,p_nonce text,p_epoch bigint,p_purpose text) returns jsonb
language plpgsql security definer set search_path='' as $$
declare ctl private.chat_push_external_control_v1%rowtype;cfg private.chat_push_config_v1%rowtype;mode_name text;secret text;run_id uuid;current_epoch bigint;
begin
 current_epoch:=floor(extract(epoch from clock_timestamp()))::bigint;
 if p_revision is null or p_nonce is null or p_nonce !~ '^[0-9a-f]{64}$'
 or p_epoch is null or p_epoch<current_epoch-90 or p_epoch>current_epoch+15
 or p_purpose is null or p_purpose not in ('probe','tick') then return null;end if;
 select * into ctl from private.chat_push_external_control_v1 where singleton for update;
 select * into cfg from private.chat_push_config_v1 where singleton;
 if ctl.signing_revision is distinct from p_revision
 or (ctl.last_tick_minute is not null and p_epoch/60<=ctl.last_tick_minute) then return null;end if;
 if p_purpose='probe' and (not ctl.probe_requested or cfg.enabled) then return null;end if;
 -- One successful signature per scheduled minute, even idle. No payload,
 -- member or device identifiers are stored by this marker.
 update private.chat_push_external_control_v1 set last_tick_minute=p_epoch/60 where singleton;
 if p_purpose='probe' then
  if not ctl.probe_requested or cfg.enabled then return null;end if;
  mode_name:='probe';
 elsif not ctl.scheduler_enabled then return jsonb_build_object('mode','idle');
 elsif ctl.bootstrap_requested and not cfg.enabled and cfg.vapid_public_key is null and ctl.vault_key_id is null then
  if (select count(*) from private.chat_push_external_runs_v1 where mode='bootstrap' and created_at>=now()-interval '1 day')>=3 then return jsonb_build_object('mode','idle');end if;
  mode_name:='bootstrap';
 elsif cfg.enabled and ctl.vault_key_id is not null and cfg.vapid_public_key is not null and private.chat_push_work_pending_v1() then
  select decrypted_secret into secret from vault.decrypted_secrets where id=ctl.vault_key_id and name='sakura_chat_push_v1_vapid';
  if secret is null or secret !~ '^[A-Za-z0-9_-]{43}$' then return null;end if;
  mode_name:='deliver';
 else return jsonb_build_object('mode','idle');end if;
 if exists(select from private.chat_push_external_runs_v1 where token_hash=extensions.digest(p_nonce,'sha256'))
 then return null;end if;
 if exists(select from private.chat_push_external_runs_v1 where created_at>=now()-interval '1 minute')
 or (select count(*) from private.chat_push_external_runs_v1 where created_at>=now()-interval '30 days')>=5000 then return jsonb_build_object('mode','idle');end if;
 delete from private.chat_push_external_runs_v1 where created_at<now()-interval '30 days';
 insert into private.chat_push_external_runs_v1(token_hash,signing_revision,mode)
 values(extensions.digest(p_nonce,'sha256'),p_revision,mode_name) on conflict(token_hash) do nothing returning id into run_id;
 if run_id is null then return null;end if;
 if mode_name='probe' then
  update private.chat_push_external_control_v1 set probe_requested=false where singleton;
  return jsonb_build_object('mode','probe');
 elsif mode_name='bootstrap' then return jsonb_build_object('mode','bootstrap');end if;
 return jsonb_build_object('mode','deliver','publicKey',cfg.vapid_public_key,'privateKey',secret);
end $$;
-- Only a real successful crypto probe in Edge marks the consumed run.
-- Lost response can be verified by operator from finished_at without retries.
create function public.finish_chat_push_external_probe_v1(p_revision uuid,p_nonce text) returns boolean
language plpgsql security definer set search_path='' as $$
declare ctl private.chat_push_external_control_v1%rowtype;
begin
 if p_revision is null or p_nonce is null or p_nonce !~ '^[0-9a-f]{64}$' then return false;end if;
 select * into ctl from private.chat_push_external_control_v1 where singleton for update;
 if ctl.signing_revision is distinct from p_revision then return false;end if;
 update private.chat_push_external_runs_v1 set finished_at=clock_timestamp()
 where token_hash=extensions.digest(p_nonce,'sha256') and signing_revision=p_revision
 and mode='probe' and finished_at is null and created_at>=clock_timestamp()-interval '90 seconds';
 return found;
end $$;
-- First VAPID keypair only, generated in Edge. Not returned to scheduler.
-- Old revisions and consumed probe/delivery tokens cannot save a VAPID key.
create function public.save_chat_push_external_vapid_v1(p_revision uuid,p_nonce text,p_public text,p_private text) returns boolean
language plpgsql security definer set search_path='' as $$
declare ctl private.chat_push_external_control_v1%rowtype;cfg private.chat_push_config_v1%rowtype;job private.chat_push_external_runs_v1%rowtype;secret_id uuid;
begin
 if p_revision is null or p_nonce is null or p_nonce !~ '^[0-9a-f]{64}$' or p_public is null or p_public !~ '^[A-Za-z0-9_-]{87}$'
 or p_private is null or p_private !~ '^[A-Za-z0-9_-]{43}$' then return false;end if;
 select * into ctl from private.chat_push_external_control_v1 where singleton for update;
 select * into cfg from private.chat_push_config_v1 where singleton for update;
 if ctl.signing_revision is distinct from p_revision or not ctl.scheduler_enabled or not ctl.bootstrap_requested
 or ctl.vault_key_id is not null or cfg.enabled or cfg.vapid_public_key is not null then return false;end if;
 select * into job from private.chat_push_external_runs_v1 where token_hash=extensions.digest(p_nonce,'sha256')
 and signing_revision=p_revision and mode='bootstrap' and finished_at is null and created_at>=clock_timestamp()-interval '90 seconds' for update;
 if not found then return false;end if;
 if exists(select from vault.secrets where name='sakura_chat_push_v1_vapid') then return false;end if;
 secret_id:=vault.create_secret(p_private,'sakura_chat_push_v1_vapid','SAKURA ONE beta chat web push private key');
 if secret_id is null then raise exception 'Push key storage failed';end if;
 update private.chat_push_external_control_v1 set vault_key_id=secret_id,bootstrap_requested=false where singleton;
 update private.chat_push_config_v1 set vapid_public_key=p_public where singleton;
 update private.chat_push_external_runs_v1 set finished_at=clock_timestamp() where id=job.id;
 return true;
end $$;
revoke all on function private.chat_push_work_pending_v1(),public.chat_push_external_key_v1(),
 public.take_chat_push_external_v1(uuid,text,bigint,text),public.finish_chat_push_external_probe_v1(uuid,text),public.save_chat_push_external_vapid_v1(uuid,text,text,text)
 from public,anon,authenticated,service_role;
grant execute on function public.chat_push_external_key_v1(),public.take_chat_push_external_v1(uuid,text,bigint,text),public.finish_chat_push_external_probe_v1(uuid,text),
 public.save_chat_push_external_vapid_v1(uuid,text,text,text) to service_role;
commit;
