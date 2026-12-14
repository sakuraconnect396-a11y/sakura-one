-- Candidate only, after legacy_notice_access_v1.sql. No worker or schedule is installed.
begin;
do $guard$
declare fn regprocedure;
begin
 foreach fn in array array['public.claim_push_deliveries(integer)'::regprocedure,
                            'public.cancel_invalid_push_deliveries()'::regprocedure] loop
  if has_function_privilege('anon',fn,'EXECUTE')
     or has_function_privilege('authenticated',fn,'EXECUTE')
     or not has_function_privilege('service_role',fn,'EXECUTE') then
   raise exception 'Unexpected queue function privileges';
  end if;
 end loop;
end
$guard$;

-- Bound the queue scans without changing the existing queue payload.
create index if not exists push_pending_due_v1_idx on public.push_delivery_queue(next_attempt_at,id) where status='pending';
create index if not exists push_processing_age_v1_idx on public.push_delivery_queue(processing_started_at) where status='processing';

-- Reject unexpected catalog drift before installing the candidate.
do $catalog$
begin
 if not exists(select from pg_catalog.pg_attribute where attrelid='public.push_delivery_queue'::regclass and attname='sent_at' and atttypid='pg_catalog.timestamptz'::regtype and not attisdropped)
 then raise exception 'Queue sent_at timestamp contract missing'; end if;
 if not exists(select from pg_catalog.pg_attribute where attrelid='public.push_delivery_queue'::regclass and attname='processing_started_at' and atttypid='pg_catalog.timestamptz'::regtype and not attisdropped)
 then raise exception 'Queue processing timestamp contract missing'; end if;
end
$catalog$;
-- The worker has no end-user session. Check the recipient, not auth.uid().
create function private.push_eligible_v1(notice uuid,subscription uuid)
returns boolean language sql stable security invoker set search_path='' as $$
 select exists (
   select from public.notifications n
   join public.push_subscriptions s on s.id=subscription and s.user_id=n.user_id
   where n.id=notice and n.read_at is null and s.enabled
     and private.team_poll_access_052(n.team_id,n.user_id)
     and not exists (
       select from public.notification_settings ns
       where ns.team_id=n.team_id and ns.user_id=n.user_id
         and ns.notification_type=n.notification_type and not ns.enabled
     )
     and (n.notification_type<>'chat' or exists (
       select from public.chat_messages m join public.chat_rooms r
         on r.team_id=m.team_id and r.id=m.room_id
       where m.team_id=n.team_id and m.id=n.reference_id and m.deleted_at is null
         and not r.archived and (r.room_type='team' or exists (
           select from public.chat_room_members rm
           where rm.team_id=r.team_id and rm.room_id=r.id and rm.user_id=n.user_id
         ))
     ))
 )
$$;
revoke all on function private.push_eligible_v1(uuid,uuid) from public,anon,authenticated,service_role;

create or replace function public.cancel_invalid_push_deliveries()
returns integer language plpgsql security definer set search_path='' as $$
declare n integer;
begin
 update public.push_delivery_queue q set status='cancelled',processing_started_at=null
 where q.status='pending' and (q.attempt_count is null or q.attempt_count<0 or q.attempt_count>=5 or q.next_attempt_at is null or not private.push_eligible_v1(q.notification_id,q.subscription_id));
 get diagnostics n=row_count;
 return n;
end $$;

-- Worker-only last check. Attempt number fences stale workers after a reclaim.
-- A true result is not an atomic guarantee across an external network request.
create function public.recheck_push_delivery_v1(p_id uuid,p_attempt integer)
returns boolean language plpgsql security definer set search_path='' as $$
declare job public.push_delivery_queue%rowtype;
begin
 if p_id is null or p_attempt is null or p_attempt not between 1 and 5 then return false; end if;
 select * into job from public.push_delivery_queue
 where id=p_id and status='processing' and attempt_count=p_attempt
   and processing_started_at is not null for update;
 if not found then return false; end if;
 if job.processing_started_at>now()-interval '30 minutes'
    and job.processing_started_at<=now()
    and private.push_eligible_v1(job.notification_id,job.subscription_id) is true then return true; end if;
 update public.push_delivery_queue set status='cancelled',processing_started_at=null
 where id=p_id;
 return false;
end $$;
revoke all on function public.recheck_push_delivery_v1(uuid,integer) from public,anon,authenticated;
grant execute on function public.recheck_push_delivery_v1(uuid,integer) to service_role;
-- One authorization ticket per queue attempt. No external payload is stored.
create table private.push_send_ticket_v1 (
 queue_id uuid not null references public.push_delivery_queue(id) on delete cascade,
 attempt integer not null check (attempt>0),
 primary key(queue_id,attempt)
);
alter table private.push_send_ticket_v1 enable row level security;
revoke all on private.push_send_ticket_v1 from public,anon,authenticated,service_role;
-- Candidate worker completion: fence stale attempts and never automatically retry
-- an ambiguous external send. No endpoint or secret is accepted by this RPC.
create function public.finish_push_delivery_v1(p_id uuid,p_attempt integer,p_sent boolean)
returns boolean language plpgsql security definer set search_path='' as $$
begin
 if p_id is null or p_attempt is null or p_attempt not between 1 and 5 or p_sent is null then return false; end if;
 update public.push_delivery_queue
 set status=case when p_sent then 'sent' else 'cancelled' end,
     sent_at=case when p_sent then now() else null end,
     processing_started_at=null
 where id=p_id and status='processing' and attempt_count=p_attempt
   and processing_started_at is not null
   and (not p_sent or (processing_started_at>now()-interval '30 minutes' and processing_started_at<=now()))
   and (not p_sent or exists(select from private.push_send_ticket_v1 t where t.queue_id=p_id and t.attempt=p_attempt));
 return found;
end $$;
revoke all on function public.finish_push_delivery_v1(uuid,integer,boolean) from public,anon,authenticated;
grant execute on function public.finish_push_delivery_v1(uuid,integer,boolean) to service_role;
-- Quarantine abandoned attempts; never put an uncertain delivery back in pending.
create function public.quarantine_stale_push_v1()
returns integer language plpgsql security definer set search_path='' as $$
declare n integer;
begin
 update public.push_delivery_queue
 set status='cancelled',processing_started_at=null
 where status='processing' and (processing_started_at is null or processing_started_at>now() or processing_started_at<=now()-interval '30 minutes');
 get diagnostics n=row_count;
 return n;
end $$;
revoke all on function public.quarantine_stale_push_v1() from public,anon,authenticated;
grant execute on function public.quarantine_stale_push_v1() to service_role;
-- Block legacy RPCs from client roles if present; scheduled owner calls must
-- still be stopped and inspected separately before applying this candidate.
do $legacy$
declare fn regprocedure;
begin
 for fn in select p.oid::regprocedure from pg_catalog.pg_proc p
 join pg_catalog.pg_namespace n on n.oid=p.pronamespace
 where n.nspname='public' and p.proname in ('finish_push_delivery','recover_push_deliveries') and p.prokind='f'
 loop
  execute format('revoke execute on function %s from public,anon,authenticated,service_role',fn);
 end loop;
end
$legacy$;
create function public.authorize_push_send_once_v1(p_id uuid,p_attempt integer)
returns boolean language plpgsql security definer set search_path='' as $$
begin
 if public.recheck_push_delivery_v1(p_id,p_attempt) is distinct from true then return false; end if;
 insert into private.push_send_ticket_v1(queue_id,attempt) values(p_id,p_attempt)
 on conflict do nothing;
 return found;
end $$;
revoke all on function public.authorize_push_send_once_v1(uuid,integer) from public,anon,authenticated;
grant execute on function public.authorize_push_send_once_v1(uuid,integer) to service_role;
-- Worker-only aggregate diagnostics; never return recipient IDs or payloads.
create function public.push_queue_health_v1()
returns table(pending bigint,due bigint,processing bigint,stale bigint,sent bigint,cancelled bigint)
language sql stable security definer set search_path='' as $$
 select count(*) filter(where status='pending'),
 count(*) filter(where status='pending' and next_attempt_at<=now()),
 count(*) filter(where status='processing'),
 count(*) filter(where status='processing' and (processing_started_at is null or processing_started_at>now() or processing_started_at<=now()-interval '30 minutes')),
 count(*) filter(where status='sent'),
 count(*) filter(where status='cancelled')
 from public.push_delivery_queue
$$;
revoke all on function public.push_queue_health_v1() from public,anon,authenticated;
grant execute on function public.push_queue_health_v1() to service_role;
-- Bounded maintenance entry point for a future scheduler. No network calls.
create function public.maintain_push_queue_v1(p_limit integer default 100)
returns table(invalid_cancelled integer,stale_cancelled integer)
language plpgsql security definer set search_path='' as $$
begin
 with candidates as (
 select q.id from public.push_delivery_queue q
 where q.status='pending' and (q.attempt_count is null or q.attempt_count<0 or q.attempt_count>=5 or q.next_attempt_at is null or not private.push_eligible_v1(q.notification_id,q.subscription_id))
 order by q.id limit least(greatest(coalesce(p_limit,100),1),500) for update skip locked
 )
 update public.push_delivery_queue q set status='cancelled',processing_started_at=null
 from candidates c where q.id=c.id;
 get diagnostics invalid_cancelled=row_count;
 with candidates as (
 select q.id from public.push_delivery_queue q where q.status='processing'
 and (q.processing_started_at is null or q.processing_started_at>now() or q.processing_started_at<=now()-interval '30 minutes')
 order by q.processing_started_at nulls first,q.id
 limit least(greatest(coalesce(p_limit,100),1),500) for update skip locked
 )
 update public.push_delivery_queue q set status='cancelled',processing_started_at=null
 from candidates c where q.id=c.id;
 get diagnostics stale_cancelled=row_count;
 return next;
end $$;
revoke all on function public.maintain_push_queue_v1(integer) from public,anon,authenticated;
grant execute on function public.maintain_push_queue_v1(integer) to service_role;
create or replace function public.claim_push_deliveries(p_limit integer default 50)
returns setof public.push_delivery_queue language plpgsql security definer set search_path='' as $$
begin
 perform public.maintain_push_queue_v1(100);
 -- Recheck in the selection statement as new work can arrive after cleanup.
 return query
 with selected as (
   select q.id from public.push_delivery_queue q
   where q.status='pending' and q.next_attempt_at<=now() and q.attempt_count between 0 and 4
     and private.push_eligible_v1(q.notification_id,q.subscription_id)
   order by q.next_attempt_at,q.id
   limit least(greatest(coalesce(p_limit,50),1),100)
   for update skip locked
 )
 update public.push_delivery_queue q
 set status='processing',attempt_count=q.attempt_count+1,processing_started_at=now(),sent_at=null
 from selected s where q.id=s.id returning q.*;
end $$;
-- Explicitly retire only a processing attempt that has never received a send ticket.
-- This allows a safe retry after a local preparation failure, not a network failure.
create function public.defer_unsent_push_v1(p_id uuid,p_attempt integer)
returns boolean language plpgsql security definer set search_path='' as $$
declare job public.push_delivery_queue%rowtype;
begin
 if p_id is null or p_attempt is null or p_attempt<1 or p_attempt>=5 then return false; end if;
 select * into job from public.push_delivery_queue where id=p_id and status='processing'
 and attempt_count=p_attempt and processing_started_at>now()-interval '30 minutes' and processing_started_at<=now() for update;
 if not found then return false; end if;
 if exists(select from private.push_send_ticket_v1 where queue_id=p_id and attempt=p_attempt) then return false; end if;
 if private.push_eligible_v1(job.notification_id,job.subscription_id) is distinct from true then return false; end if;
 update public.push_delivery_queue set status='pending',processing_started_at=null,sent_at=null,
 next_attempt_at=now()+make_interval(secs=>60*p_attempt) where id=p_id;
 return found;
end $$;
revoke all on function public.defer_unsent_push_v1(uuid,integer) from public,anon,authenticated;
grant execute on function public.defer_unsent_push_v1(uuid,integer) to service_role;
-- Retention is opt-in and bounded; preserve pending/processing and recent history.
create function public.prune_sent_push_v1(p_limit integer default 100)
returns integer language plpgsql security definer set search_path='' as $$
declare n integer;
begin
 with candidates as (
 select q.id from public.push_delivery_queue q
 where q.status='sent' and q.sent_at<now()-interval '90 days'
 and q.processing_started_at is null
 order by q.sent_at,q.id limit least(greatest(coalesce(p_limit,100),1),500)
 for update skip locked
 )
 delete from public.push_delivery_queue q using candidates c where q.id=c.id;
 get diagnostics n=row_count;
 return n;
end $$;
revoke all on function public.prune_sent_push_v1(integer) from public,anon,authenticated,service_role;
-- Read-only retention preview; no user identifiers or message content.
create function public.preview_sent_push_retention_v1()
returns table(eligible bigint,oldest_sent_at timestamptz)
language sql stable security definer set search_path='' as $$
 select count(*),min(q.sent_at) from public.push_delivery_queue q
 where q.status='sent' and q.sent_at<now()-interval '90 days'
 and q.processing_started_at is null
$$;
revoke all on function public.preview_sent_push_retention_v1() from public,anon,authenticated,service_role;
create index if not exists push_sent_retention_v1_idx on public.push_delivery_queue(sent_at,id)
 where status='sent' and processing_started_at is null;
commit;
