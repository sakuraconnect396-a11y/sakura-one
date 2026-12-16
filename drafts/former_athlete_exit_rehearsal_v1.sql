-- Local rehearsal only. Do not add to the deployment or Data API.
-- Requires the exit preview and athlete-first invitation candidates.
begin;

create table private.former_athlete_exit_receipts_v1 (
 request_id uuid primary key,
 team_id uuid not null,
 athlete_id uuid not null,
 actor_id uuid not null,
 exit_status text not null check (exit_status in ('graduated','withdrawn')),
 confirmed_impact jsonb not null,
 transaction_id xid8 not null,
 completed_at timestamptz not null default clock_timestamp(),
 unique(team_id,athlete_id)
);
alter table private.former_athlete_exit_receipts_v1 enable row level security;
revoke all on table private.former_athlete_exit_receipts_v1 from public,anon,authenticated;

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
 end if;
 raise exception 'Roster exit requires the reviewed workflow' using errcode='42501';
end $$;
revoke all on function private.guard_former_athlete_status_v1() from public,anon,authenticated;
create trigger guard_former_athlete_status_v1
 after insert or update on public.athletes
 for each row execute function private.guard_former_athlete_status_v1();

create function private.rehearse_former_athlete_exit_v1(
 p_team uuid,p_athlete uuid,p_status text,p_request uuid,p_confirmed_impact jsonb
) returns jsonb language plpgsql security invoker set search_path='' as $$
declare
 actor uuid := auth.uid();
 restored private.former_athlete_exit_receipts_v1%rowtype;
 impact jsonb;
 linked_count integer;
 invite_count integer;
 action_time timestamptz;
 saved_status text;
begin
 if actor is null or not public.is_team_coach(p_team) then
  raise exception 'Exit unavailable' using errcode='42501';
 end if;
 if p_status is null or p_status not in ('graduated','withdrawn')
    or p_request is null or jsonb_typeof(p_confirmed_impact) is distinct from 'object' then
  raise exception 'Invalid exit confirmation' using errcode='22023';
 end if;

 perform 1 from public.athletes a
 where a.team_id=p_team and a.id=p_athlete
 for no key update;
 if not found then raise exception 'Exit unavailable' using errcode='42501'; end if;

 perform 1 from public.team_members m
 where m.team_id=p_team and m.user_id=actor and m.role='coach'
 for share;
 if not found then raise exception 'Exit unavailable' using errcode='42501'; end if;

 select * into restored from private.former_athlete_exit_receipts_v1 where request_id=p_request;
 if found then
  if restored.team_id=p_team and restored.athlete_id=p_athlete and restored.actor_id=actor
     and restored.exit_status=p_status and restored.confirmed_impact=p_confirmed_impact then
   return jsonb_build_object('status',p_status,'already_applied',true);
  end if;
  raise exception 'Exit request does not match' using errcode='22023';
 end if;

 -- Issuance and acceptance now take the same athlete lock first. Standalone
 -- revocation only locks the invite and does not need the athlete lock.
 perform 1 from public.team_invites i
 where i.team_id=p_team and i.athlete_id=p_athlete
   and i.used_at is null and i.revoked_at is null
 order by i.id for update;
 impact := private.former_athlete_exit_preview_v1(p_team,p_athlete,p_status);
 if impact is distinct from p_confirmed_impact then
  raise exception 'Exit impact changed; review again' using errcode='40001';
 end if;

 action_time := clock_timestamp();
 update public.team_invites i set revoked_at=action_time
 where i.team_id=p_team and i.athlete_id=p_athlete
   and i.used_at is null and i.revoked_at is null and i.expires_at>action_time;
 get diagnostics invite_count = row_count;

 delete from public.parent_links l
 where l.team_id=p_team and l.athlete_id=p_athlete;
 get diagnostics linked_count = row_count;
 if linked_count is distinct from (impact->>'guardian_links')::integer
    or invite_count is distinct from (impact->>'pending_invites')::integer then
  raise exception 'Exit impact changed; review again' using errcode='40001';
 end if;

 insert into private.former_athlete_exit_receipts_v1
 (request_id,team_id,athlete_id,actor_id,exit_status,confirmed_impact,transaction_id)
 values (p_request,p_team,p_athlete,actor,p_status,impact,pg_current_xact_id());

 update public.athletes a set status=p_status
 where a.team_id=p_team and a.id=p_athlete and a.status in ('active','paused')
 returning a.status into saved_status;
 if saved_status is distinct from p_status then
  raise exception 'Athlete is no longer enrolled' using errcode='55000';
 end if;

 -- This is NOT full team access revocation: do not remove membership rows,
 -- all-team chat access, or entitlements until each is reviewed separately.
 return jsonb_build_object('status',p_status,'already_applied',false,
  'guardian_links_removed',linked_count,'pending_invites_revoked',invite_count);
end $$;
revoke all on function private.rehearse_former_athlete_exit_v1(uuid,uuid,text,uuid,jsonb) from public,anon,authenticated;

commit;
