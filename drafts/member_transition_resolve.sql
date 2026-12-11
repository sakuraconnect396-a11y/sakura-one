-- Draft only; depends on member_transition_requests.sql.
-- Confirmation is acknowledgement, not formal membership termination.
begin;
alter table public.member_transition_requests add column resolved_by uuid, add column resolved_at timestamptz;
create schema if not exists private;
create function private.resolve_member_transition(p_team uuid,p_id uuid,p_action text)
returns text language plpgsql security definer set search_path='' as $$
declare r public.member_transition_requests%rowtype; target text;
begin
 if auth.uid() is null or not public.is_team_member(p_team) then raise exception 'Not authorized' using errcode='42501'; end if;
 if p_action is null or p_action not in ('review','cancel') then raise exception 'Invalid action'; end if;
 select * into r from public.member_transition_requests where team_id=p_team and id=p_id for update;
 if not found then raise exception 'Request unavailable' using errcode='42501'; end if;
 if p_action='review' then
  if not public.is_team_coach(p_team) then raise exception 'Not authorized' using errcode='42501'; end if;
  target:='reviewed';
 else
  if r.submitted_by is distinct from auth.uid() or not public.can_manage_attendance(p_team,r.athlete_id) then raise exception 'Not authorized' using errcode='42501'; end if;
  target:='cancelled';
 end if;
 if r.status=target then return target; end if;
 if r.status<>'pending' then raise exception 'Request already resolved' using errcode='55000'; end if;
 update public.member_transition_requests set status=target,resolved_by=auth.uid(),resolved_at=now() where team_id=p_team and id=p_id;
 return target;
end $$;
revoke all on function private.resolve_member_transition(uuid,uuid,text) from public,anon,authenticated;
grant usage on schema private to authenticated;
grant execute on function private.resolve_member_transition(uuid,uuid,text) to authenticated;
create function public.resolve_member_transition(p_team uuid,p_id uuid,p_action text)
returns text language sql security invoker set search_path='' as $$ select private.resolve_member_transition(p_team,p_id,p_action) $$;
revoke all on function public.resolve_member_transition(uuid,uuid,text) from public,anon,authenticated;
grant execute on function public.resolve_member_transition(uuid,uuid,text) to authenticated;
commit;
-- Test competing review/cancel, revoked membership, unrelated parent, anonymous,
-- and repeat calls. No direct UPDATE grants. No membership/fee/role changes.
