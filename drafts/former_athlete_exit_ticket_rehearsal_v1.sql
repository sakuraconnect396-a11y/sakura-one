-- Disposable database only. Requires the private exit rehearsal.
-- No Data API wrapper, app role grants, site, or deployment changes.
begin;

create table private.former_athlete_exit_tickets_v1 (
 ticket_id uuid primary key default gen_random_uuid(),
 team_id uuid not null,
 athlete_id uuid not null,
 actor_id uuid not null,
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
) returns jsonb language plpgsql security invoker set search_path='' as $$
declare
 actor uuid := auth.uid();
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
 snapshot := private.former_athlete_exit_review_v1(p_team,p_athlete,p_status);
 cutoff := clock_timestamp()+interval '5 minutes';
 insert into private.former_athlete_exit_tickets_v1(team_id,athlete_id,actor_id,exit_status,review,expires_at)
 values(p_team,p_athlete,actor,p_status,snapshot,cutoff) returning ticket_id into ticket;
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
returns jsonb language plpgsql security invoker set search_path='' as $$
declare
 pending private.former_athlete_exit_tickets_v1%rowtype;
 decision jsonb;
begin
 if auth.uid() is null then
  raise exception 'Exit ticket unavailable' using errcode='42501';
 end if;
 select * into pending from private.former_athlete_exit_tickets_v1 t
 where t.ticket_id=p_ticket and t.actor_id=auth.uid() for update;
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

commit;
