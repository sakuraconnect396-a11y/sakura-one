-- Isolated model of queue columns only. No endpoint, credentials, or network.
create table public.push_subscriptions(id uuid primary key,user_id uuid,enabled boolean);
create table public.notification_settings(team_id uuid,user_id uuid,notification_type text,enabled boolean);
create table public.push_delivery_queue(
 id uuid primary key default gen_random_uuid(), notification_id uuid, subscription_id uuid,
 status text default 'pending', attempt_count integer default 0,
 next_attempt_at timestamptz default now(), processing_started_at timestamptz, sent_at timestamptz
);
-- Existing signatures and grants must survive replacement.
create function public.cancel_invalid_push_deliveries() returns integer
 language sql security definer set search_path='' as $$select 0$$;
create function public.claim_push_deliveries(p_limit integer default 50)
 returns setof public.push_delivery_queue language sql security definer set search_path=''
 as $$select * from public.push_delivery_queue where false$$;
revoke all on function public.cancel_invalid_push_deliveries(),public.claim_push_deliveries(integer)
 from public,anon,authenticated;
grant execute on function public.cancel_invalid_push_deliveries(),public.claim_push_deliveries(integer)
 to service_role;

-- Synthetic legacy RPCs: verify the candidate removes their worker grants.
create function public.finish_push_delivery(p_id uuid,p_sent boolean) returns void
 language plpgsql security definer set search_path='' as $$begin return; end$$;
create function public.recover_push_deliveries() returns integer
 language sql security definer set search_path='' as $$select 0$$;
revoke all on function public.finish_push_delivery(uuid,boolean),public.recover_push_deliveries() from public,anon,authenticated;
grant execute on function public.finish_push_delivery(uuid,boolean),public.recover_push_deliveries() to service_role;
