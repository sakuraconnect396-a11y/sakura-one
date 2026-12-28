-- Alternative synchronous HTTP candidate. pg_net grants could not be safely
-- withdrawn on the older beta provider; that migration rolled back in full.
-- No request queue. A short-lived one-use nonce is signed inside the DB;
-- both the signing secret and VAPID private key live in Vault.
begin;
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
commit;
