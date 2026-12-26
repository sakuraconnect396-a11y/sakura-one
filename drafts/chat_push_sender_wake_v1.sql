-- Candidate ONLY. Apply with guarded chat_push_devices_v1, not old provider
-- http/pg_net/cron migrations. No external scheduler or extension. Default OFF.
begin;
create table private.chat_push_sender_control_v1(
 singleton boolean primary key default true check(singleton),
 enabled boolean not null default false,
 bootstrap_requested boolean not null default false,
 bootstrap_actor uuid,
 bootstrap_session uuid,
 bootstrap_ticket uuid,
 bootstrap_at timestamptz,
 vault_key_id uuid
);
insert into private.chat_push_sender_control_v1(singleton) values(true);
create table private.chat_push_sender_runs_v1(
 message_id uuid primary key references private.chat_dispatch_v1(id),
 actor uuid not null,
 session_id uuid not null,
 team_id uuid not null,
 run_id uuid not null unique default gen_random_uuid(),
 created_at timestamptz not null default clock_timestamp(),
 claimed integer not null default 0 check(claimed between 0 and 50)
);
create index chat_push_sender_runs_time_v1 on private.chat_push_sender_runs_v1(created_at);
alter table private.chat_push_sender_control_v1 enable row level security;
alter table private.chat_push_sender_runs_v1 enable row level security;
revoke all on private.chat_push_sender_control_v1,private.chat_push_sender_runs_v1 from public,anon,authenticated,service_role;

-- No browser receives a VAPID key, endpoint, recipient list or run identifier.
-- Edge first verifies bearer via Auth getUser and extracts its signed session_id.
create function private.chat_push_sender_owns_v1(p_actor uuid,p_session uuid,p_team uuid,p_message uuid)
returns boolean language sql stable security invoker set search_path='' as $$
 select private.chat_push_session_valid_v1(p_actor,p_session) and exists(
  select 1 from private.chat_dispatch_v1 m where m.id=p_message and m.team_id=p_team
   and m.author_id=p_actor and m.withdrawn_at is null and m.created_at>=now()-interval '10 minutes'
   and m.created_at<=now() and m.author_role=private.team_message_role_052(p_team,p_actor))
$$;
create function public.begin_chat_push_sender_v1(p_actor uuid,p_session uuid,p_team uuid,p_message uuid)
returns jsonb language plpgsql security definer set search_path='' as $$
declare ctl private.chat_push_sender_control_v1%rowtype;cfg private.chat_push_config_v1%rowtype;run uuid;secret text;
begin
 if p_actor is null or p_session is null or p_team is null or p_message is null
 or not private.chat_push_sender_owns_v1(p_actor,p_session,p_team,p_message) then return null;end if;
 select * into ctl from private.chat_push_sender_control_v1 where singleton for update;
 select * into cfg from private.chat_push_config_v1 where singleton;
 if not ctl.enabled or not cfg.enabled or ctl.vault_key_id is null or cfg.vapid_public_key is null then return null;end if;
 -- One bounded event-driven wake per confirmed message; no idle calls create rows.
 delete from private.chat_push_sender_runs_v1 where created_at<now()-interval '30 days';
 if exists(select 1 from private.chat_push_sender_runs_v1 where message_id=p_message)
 or (select count(*) from private.chat_push_sender_runs_v1 where created_at>=now()-interval '30 days')>=5000
 or (select count(*) from private.chat_push_sender_runs_v1 where actor=p_actor and created_at>=now()-interval '1 day')>=100
 or not exists(select 1 from private.chat_push_devices_v1 s where private.chat_push_eligible_v1(s.id,p_message)
     and not exists(select 1 from private.chat_push_tickets_v1 z where z.device_id=s.id and z.message_id=p_message)) then return null;end if;
 select decrypted_secret into secret from vault.decrypted_secrets where id=ctl.vault_key_id and name='sakura_chat_push_v1_vapid';
 if secret is null or secret !~ '^[A-Za-z0-9_-]{43}$' then return null;end if;
 insert into private.chat_push_sender_runs_v1(message_id,actor,session_id,team_id) values(p_message,p_actor,p_session,p_team)
 on conflict(message_id) do nothing returning run_id into run;
 if run is null then return null;end if;
 return jsonb_build_object('run',run,'publicKey',cfg.vapid_public_key,'privateKey',secret);
end $$;
-- Claim exclusively the verified sender's exact message. Shared delivery caps
-- and unique device/message tickets still protect both scheduler styles.
create function public.claim_chat_push_sender_v1(p_run uuid,p_limit integer default 5)
returns table(ticket_id uuid) language plpgsql security definer set search_path='' as $$
declare job private.chat_push_sender_runs_v1%rowtype;cfg private.chat_push_config_v1%rowtype;max_jobs integer;claimed_now integer;
begin
 select * into job from private.chat_push_sender_runs_v1 where run_id=p_run for update;
 if not found or job.created_at<now()-interval '2 minutes' or job.claimed>=50
 or not private.chat_push_sender_owns_v1(job.actor,job.session_id,job.team_id,job.message_id) then return;end if;
 select * into cfg from private.chat_push_config_v1 where singleton for update;
 if not cfg.enabled or cfg.vapid_public_key is null or not exists(select 1 from private.chat_push_sender_control_v1 where singleton and enabled) then return;end if;
 delete from private.chat_push_tickets_v1 where created_at<now()-interval '30 days';
 delete from private.chat_push_devices_v1 s where s.expires_at<now()-interval '30 days'
 and not exists(select 1 from private.chat_push_tickets_v1 z where z.device_id=s.id);
 select greatest(0,least(greatest(1,least(coalesce(p_limit,1),5)),50-job.claimed,
  500-count(*) filter(where created_at>=now()-interval '1 day'),5000-count(*)))::int
 into max_jobs from private.chat_push_tickets_v1 where created_at>=now()-interval '30 days';
 if max_jobs=0 then return;end if;
 return query with candidates as (
  select s.id from private.chat_push_devices_v1 s
  where private.chat_push_eligible_v1(s.id,job.message_id)
  and not exists(select 1 from private.chat_push_tickets_v1 z where z.device_id=s.id and (z.message_id=job.message_id or z.created_at>=now()-interval '1 minute'))
  order by s.id limit max_jobs
 ), inserted as (
  insert into private.chat_push_tickets_v1(device_id,message_id) select id,job.message_id from candidates
  on conflict(device_id,message_id) do nothing returning id
 ) select id from inserted;
 get diagnostics claimed_now=row_count;
 update private.chat_push_sender_runs_v1 set claimed=job.claimed+claimed_now where run_id=p_run;
end $$;
-- Only a ticket belonging to this exact run may be authorized. Recheck the
-- sender's session/role again just before releasing the endpoint server-side.
create function public.authorize_chat_push_sender_v1(p_run uuid,p_ticket uuid)
returns jsonb language plpgsql security definer set search_path='' as $$
declare job private.chat_push_sender_runs_v1%rowtype;target private.chat_push_tickets_v1%rowtype;
begin
 select * into job from private.chat_push_sender_runs_v1 where run_id=p_run;
 if not found then return null;end if;
 select * into target from private.chat_push_tickets_v1 where id=p_ticket and message_id=job.message_id and status='claimed' for update;
 if not found then return null;end if;
 if job.created_at<now()-interval '2 minutes' or not private.chat_push_sender_owns_v1(job.actor,job.session_id,job.team_id,job.message_id)
 or not exists(select 1 from private.chat_push_sender_control_v1 where singleton and enabled) then
  update private.chat_push_tickets_v1 set status='cancelled' where id=p_ticket;return null;end if;
 return public.authorize_chat_push_v1(p_ticket);
end $$;
-- Bootstrap has no automatic signup, owner-only gate before a verified coach
-- can ask the Edge to generate a single keypair. The notification toggle remains OFF.
create function public.begin_chat_push_sender_bootstrap_v1(p_actor uuid,p_session uuid,p_team uuid)
returns uuid language plpgsql security definer set search_path='' as $$
declare ctl private.chat_push_sender_control_v1%rowtype;cfg private.chat_push_config_v1%rowtype;ticket uuid;
begin
 if p_actor is null or p_session is null or p_team is null or not private.chat_push_session_valid_v1(p_actor,p_session)
 or private.team_message_role_052(p_team,p_actor) is distinct from 'coach' then return null;end if;
 select * into ctl from private.chat_push_sender_control_v1 where singleton for update;
 select * into cfg from private.chat_push_config_v1 where singleton;
 if not ctl.bootstrap_requested or ctl.enabled or cfg.enabled or cfg.vapid_public_key is not null or ctl.vault_key_id is not null
 or ctl.bootstrap_ticket is not null then return null;end if;
 ticket:=gen_random_uuid();
 update private.chat_push_sender_control_v1 set bootstrap_actor=p_actor,bootstrap_session=p_session,bootstrap_ticket=ticket,bootstrap_at=clock_timestamp() where singleton;
 return ticket;
end $$;
create function public.finish_chat_push_sender_bootstrap_v1(p_actor uuid,p_session uuid,p_team uuid,p_ticket uuid,p_public text,p_private text)
returns boolean language plpgsql security definer set search_path='' as $$
declare ctl private.chat_push_sender_control_v1%rowtype;cfg private.chat_push_config_v1%rowtype;secret_id uuid;
begin
 if p_actor is null or p_session is null or p_team is null or p_ticket is null or p_public is null or p_public !~ '^[A-Za-z0-9_-]{87}$'
 or p_private is null or p_private !~ '^[A-Za-z0-9_-]{43}$' or not private.chat_push_session_valid_v1(p_actor,p_session)
 or private.team_message_role_052(p_team,p_actor) is distinct from 'coach' then return false;end if;
 select * into ctl from private.chat_push_sender_control_v1 where singleton for update;
 select * into cfg from private.chat_push_config_v1 where singleton for update;
 if not ctl.bootstrap_requested or ctl.enabled or cfg.enabled or cfg.vapid_public_key is not null or ctl.vault_key_id is not null
 or ctl.bootstrap_ticket is distinct from p_ticket or ctl.bootstrap_actor is distinct from p_actor or ctl.bootstrap_session is distinct from p_session
 or ctl.bootstrap_at<now()-interval '90 seconds' or exists(select from vault.secrets where name='sakura_chat_push_v1_vapid') then return false;end if;
 secret_id:=vault.create_secret(p_private,'sakura_chat_push_v1_vapid','SAKURA ONE beta chat web push private key');
 if secret_id is null then raise exception 'Push key storage failed';end if;
 update private.chat_push_sender_control_v1 set vault_key_id=secret_id,bootstrap_requested=false,bootstrap_ticket=null,bootstrap_actor=null,bootstrap_session=null where singleton;
 update private.chat_push_config_v1 set vapid_public_key=p_public where singleton;
 return true;
end $$;
-- Browser-visible status is intentionally non-sensitive. Only a currently
-- authorized coach can see the operator-gated setup action; no key/device IDs.
create function public.chat_push_sender_state_v1(p_team uuid)
returns text language plpgsql stable security definer set search_path='' as $$
declare actor uuid:=auth.uid();sid uuid;role_name text;ctl private.chat_push_sender_control_v1%rowtype;cfg private.chat_push_config_v1%rowtype;
begin
 begin sid:=(auth.jwt()->>'session_id')::uuid;exception when invalid_text_representation then sid:=null;end;
 if actor is null or sid is null or p_team is null or not private.chat_push_session_valid_v1(actor,sid) then raise exception 'Session required' using errcode='42501';end if;
 role_name:=private.team_message_role_052(p_team,actor);if role_name is null then raise exception 'Membership required' using errcode='42501';end if;
 select * into ctl from private.chat_push_sender_control_v1 where singleton;
 select * into cfg from private.chat_push_config_v1 where singleton;
 if ctl.enabled and cfg.enabled and ctl.vault_key_id is not null and cfg.vapid_public_key is not null then return 'ready';end if;
 if role_name is distinct from 'coach' then return 'pending';end if;
 if ctl.vault_key_id is not null and cfg.vapid_public_key is not null then return 'prepared';end if;
 if ctl.bootstrap_requested and not ctl.enabled and not cfg.enabled and cfg.vapid_public_key is null and ctl.vault_key_id is null then
  if ctl.bootstrap_ticket is null then return 'setup';end if;
  if ctl.bootstrap_at>=now()-interval '90 seconds' then return 'preparing';end if;
  return 'review';
 end if;
 return 'pending';
end $$;
revoke all on function public.chat_push_sender_state_v1(uuid) from public,anon,authenticated,service_role;
grant execute on function public.chat_push_sender_state_v1(uuid) to authenticated;
revoke all on function private.chat_push_sender_owns_v1(uuid,uuid,uuid,uuid),public.begin_chat_push_sender_v1(uuid,uuid,uuid,uuid),
 public.claim_chat_push_sender_v1(uuid,integer),public.authorize_chat_push_sender_v1(uuid,uuid),public.begin_chat_push_sender_bootstrap_v1(uuid,uuid,uuid),
 public.finish_chat_push_sender_bootstrap_v1(uuid,uuid,uuid,uuid,text,text) from public,anon,authenticated,service_role;
grant execute on function public.begin_chat_push_sender_v1(uuid,uuid,uuid,uuid),public.claim_chat_push_sender_v1(uuid,integer),public.authorize_chat_push_sender_v1(uuid,uuid),
 public.begin_chat_push_sender_bootstrap_v1(uuid,uuid,uuid),public.finish_chat_push_sender_bootstrap_v1(uuid,uuid,uuid,uuid,text,text) to service_role;
commit;
