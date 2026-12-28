-- Candidate: apply only after the disabled device migration and catalog guard.
-- One-time scheduler nonce instead of a durable secret in pg_net headers.
-- VAPID private key generated inside Edge, stored only in Vault.
begin;
create table private.chat_push_worker_control_v1(
 singleton boolean primary key default true check(singleton),
 scheduler_enabled boolean not null default false,
 bootstrap_requested boolean not null default false,
 gateway_anon_jwt text,
 vault_key_id uuid,
 check(gateway_anon_jwt is null or (length(gateway_anon_jwt) between 80 and 4096 and gateway_anon_jwt ~ '^[A-Za-z0-9_-]+[.][A-Za-z0-9_-]+[.][A-Za-z0-9_-]+$'))
);
insert into private.chat_push_worker_control_v1(singleton) values(true);
create table private.chat_push_worker_runs_v1(
 id uuid primary key default gen_random_uuid(),
 token_hash bytea not null unique check(octet_length(token_hash)=32),
 mode text not null check(mode in ('bootstrap','deliver','probe')),
 net_request_id bigint unique,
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
-- Operator/cron only; no API role can mint a worker nonce. Only return the
-- plaintext inside the scheduler transaction. Hash stored, expires in 90 s.
-- At most one request/minute and 5,000/rolling 30d (incl probes/bootstrap).
create function private.chat_push_issue_worker_v1(p_probe boolean default false)
returns text language plpgsql security definer set search_path='' as $$
declare ctl private.chat_push_worker_control_v1%rowtype;cfg private.chat_push_config_v1%rowtype;mode_name text;nonce text;
begin
 if p_probe is null then return null;end if;
 select * into ctl from private.chat_push_worker_control_v1 where singleton for update;
 select * into cfg from private.chat_push_config_v1 where singleton;
 if exists(select from private.chat_push_worker_runs_v1 where created_at>=now()-interval '1 minute')
 or (select count(*) from private.chat_push_worker_runs_v1 where created_at>=now()-interval '30 days')>=5000
 then return null;end if;
 if p_probe and not cfg.enabled then mode_name:='probe';
 elsif not ctl.scheduler_enabled then return null;
 elsif ctl.bootstrap_requested and not cfg.enabled and cfg.vapid_public_key is null and ctl.vault_key_id is null then
  -- At most 3 bootstrap attempts during one day, after which review status.
  if (select count(*) from private.chat_push_worker_runs_v1 where mode='bootstrap' and created_at>=now()-interval '1 day')>=3 then return null;end if;
  mode_name:='bootstrap';
 elsif cfg.enabled and ctl.vault_key_id is not null and private.chat_push_work_pending_v1() then mode_name:='deliver';
 else return null;end if;
 delete from private.chat_push_worker_runs_v1 where created_at<now()-interval '30 days';
 nonce:=encode(extensions.gen_random_bytes(32),'hex');
 insert into private.chat_push_worker_runs_v1(token_hash,mode) values(extensions.digest(nonce,'sha256'),mode_name);
 return nonce;
end $$;
-- No replay, no browser role, no token returned and no private key in result
-- until a valid, newly consumed delivery nonce and all operator gates agree.
create function public.take_chat_push_worker_v1(p_nonce text) returns jsonb
language plpgsql security definer set search_path='' as $$
declare ctl private.chat_push_worker_control_v1%rowtype;cfg private.chat_push_config_v1%rowtype;job private.chat_push_worker_runs_v1%rowtype;secret text;
begin
 if p_nonce is null or p_nonce !~ '^[0-9a-f]{64}$' then return null;end if;
 select * into ctl from private.chat_push_worker_control_v1 where singleton for update;
 select * into cfg from private.chat_push_config_v1 where singleton;
 update private.chat_push_worker_runs_v1 set consumed_at=clock_timestamp()
  where token_hash=extensions.digest(p_nonce,'sha256') and consumed_at is null and created_at>=clock_timestamp()-interval '90 seconds'
 returning * into job;
 if not found then return null;end if;
 if job.mode='probe' and not cfg.enabled then return jsonb_build_object('mode','probe');end if;
 if not ctl.scheduler_enabled then return null;end if;
 if job.mode='bootstrap' and ctl.bootstrap_requested and not cfg.enabled and ctl.vault_key_id is null and cfg.vapid_public_key is null then
  return jsonb_build_object('mode','bootstrap');
 end if;
 if job.mode<>'deliver' or not cfg.enabled or ctl.vault_key_id is null or cfg.vapid_public_key is null then return null;end if;
 select decrypted_secret into secret from vault.decrypted_secrets where id=ctl.vault_key_id and name='sakura_chat_push_v1_vapid';
 if secret is null or secret !~ '^[A-Za-z0-9_-]{43}$' then return null;end if;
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
revoke all on function private.chat_push_work_pending_v1(),private.chat_push_issue_worker_v1(boolean),
 public.take_chat_push_worker_v1(text),public.save_chat_push_vapid_v1(text,text,text) from public,anon,authenticated,service_role;
grant execute on function public.take_chat_push_worker_v1(text),public.save_chat_push_vapid_v1(text,text,text) to service_role;
commit;
