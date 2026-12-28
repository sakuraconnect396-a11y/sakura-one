"""Compose candidate review/ticket/receipt from existing rehearsal, with scoped
role removal, session binding, and shared invitation lock. No live DB calls."""
from pathlib import Path
import re
root=Path(__file__).resolve().parents[1]
def read(n):return (root/'drafts'/n).read_text()
def replace(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b)
def body(s):return re.sub(r'(?im)^\s*(begin|commit);\s*$','',s).strip()
s=read('former_athlete_exit_rehearsal_v1.sql')
# Original confirmed fingerprint: make each guardian's role list deterministic
# and include whether the currently linked athlete has their own role.
s=replace(s,"(select a.user_id from public.athletes a where a.team_id=p_team and a.id=p_athlete),",
"""(select jsonb_build_array(a.user_id,exists(select 1 from public.team_members m where m.team_id=a.team_id and m.user_id=a.user_id and m.role='athlete')) from public.athletes a where a.team_id=p_team and a.id=p_athlete),""")
s=replace(s,"jsonb_build_array(l.parent_user_id,m.role,","""jsonb_build_array(l.parent_user_id,
   coalesce((select jsonb_agg(m.role order by m.role) from public.team_members m where m.team_id=l.team_id and m.user_id=l.parent_user_id),'[]'::jsonb),""")
s=replace(s,"from public.parent_links l left join public.team_members m\n     on m.team_id=l.team_id and m.user_id=l.parent_user_id","from public.parent_links l")
s=replace(s,"actor uuid := auth.uid();\n restored","actor uuid := private.historical_record_actor_v1();\n restored")
s=replace(s,"linked_count integer;\n invite_count integer;","linked_count integer;\n invite_count integer;\n guardian_ids uuid[];\n parent_roles_removed integer;\n athlete_roles_removed integer;")
s=replace(s,"review := private.former_athlete_exit_review_v1(p_team,p_athlete,p_status);","""select coalesce(array_agg(l.parent_user_id order by l.parent_user_id),'{}'::uuid[]) into guardian_ids from public.parent_links l
 where l.team_id=p_team and l.athlete_id=p_athlete;
 -- All app-side parent linking (accept_invite) and reviewed exits share
 -- the team advisory lock before any athlete row lock. Serialize role rows as well.
 perform 1 from public.team_members m where m.team_id=p_team
  and ((m.role='athlete' and m.user_id=beneficiary) or (m.role='parent' and m.user_id=any(guardian_ids)))
  order by m.user_id,m.role for update;
 review := private.former_athlete_exit_review_v1(p_team,p_athlete,p_status);""")
s=replace(s,"-- This is NOT full team access revocation: membership/history are kept.\n return jsonb_build_object('status',p_status,'already_applied',false,\n  'guardian_links_removed',linked_count,'pending_invites_revoked',invite_count);","""-- Remove only the former participant's athlete membership, not other roles
 -- or any record. Parent membership survives any other enrolled/paused sibling.
 delete from public.team_members m where m.team_id=p_team and m.role='athlete' and m.user_id=beneficiary
   and not exists(select 1 from public.athletes a where a.team_id=p_team and a.user_id=m.user_id and a.status in ('active','paused'));
 get diagnostics athlete_roles_removed=row_count;
 delete from public.team_members m where m.team_id=p_team and m.role='parent' and m.user_id=any(guardian_ids)
   and not exists(select 1 from public.parent_links l join public.athletes a on (a.team_id,a.id)=(l.team_id,l.athlete_id)
     where l.team_id=p_team and l.parent_user_id=m.user_id and a.status in ('active','paused'));
 get diagnostics parent_roles_removed=row_count;
 if parent_roles_removed is distinct from (impact->>'parent_team_memberships_without_other_enrolled_athletes')::integer then
  raise exception 'Exit membership impact changed; review again' using errcode='40001';
 end if;
 return jsonb_build_object('status',p_status,'already_applied',false,
  'guardian_links_removed',linked_count,'pending_invites_revoked',invite_count,
  'parent_roles_removed',parent_roles_removed,'athlete_roles_removed',athlete_roles_removed);""")
# No paid entitlement setup and no correction endpoint. Existing internal
# representative-only functions remain private; no scope/identity guess.
t=read('former_athlete_exit_ticket_rehearsal_v1.sql')
t=replace(t,"actor_id uuid not null,\n exit_status","actor_id uuid not null,\n session_id uuid not null,\n exit_status")
t=replace(t,"actor uuid := auth.uid();","actor uuid := private.historical_record_actor_v1();")
t=replace(t,"snapshot := private.former_athlete_exit_review_v1(p_team,p_athlete,p_status);", """perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('former_exit_ticket_actor_v1:'||actor::text,0));
 if (select count(*) from private.former_athlete_exit_tickets_v1 q where q.actor_id=actor and q.expires_at>clock_timestamp())>=20 then raise exception 'Exit preview limit; wait' using errcode='54000';end if;
 -- No receipt is deleted. Prune only expired ephemeral tickets for this actor,
 -- and only after the complete one-day idempotent retry window.
 delete from private.former_athlete_exit_tickets_v1 q where q.actor_id=actor and q.expires_at<clock_timestamp()-interval '1 day';
 snapshot := private.former_athlete_exit_review_v1(p_team,p_athlete,p_status);""")
t=replace(t,"insert into private.former_athlete_exit_tickets_v1(team_id,athlete_id,actor_id,exit_status,review,expires_at)\n values(p_team,p_athlete,actor,p_status,snapshot,cutoff)","insert into private.former_athlete_exit_tickets_v1(team_id,athlete_id,actor_id,session_id,exit_status,review,expires_at)\n values(p_team,p_athlete,actor,(auth.jwt()->>'session_id')::uuid,p_status,snapshot,cutoff)")
t=replace(t,"if auth.uid() is null then","if private.historical_record_actor_v1() is null then")
t=replace(t,"where t.ticket_id=p_ticket and t.actor_id=auth.uid() for update;","where t.ticket_id=p_ticket and t.actor_id=auth.uid() and t.session_id=(auth.jwt()->>'session_id')::uuid for update;")
# Only the ticket entry points run SECURITY DEFINER. Every lower-level
# write function is private, ungranted, and takes the verified actor/ticket.
t=t.replace("language plpgsql security invoker set search_path=''","language plpgsql security definer set search_path=''")
i=read('invite_expiry_v1.sql')
m=re.search(r'CREATE OR REPLACE FUNCTION public\.accept_invite\(p_code uuid\).*?\$function\$;',i,re.S);assert m
invite=replace(m.group(0),"  PERFORM 1 FROM public.athletes\n  WHERE id = anchor.athlete_id","""  PERFORM pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('former_athlete_exit_v1:'||anchor.team_id::text,0));
  PERFORM 1 FROM public.athletes
  WHERE id = anchor.athlete_id""")
wrappers="""
grant execute on function private.prepare_former_athlete_exit_ticket_v1(uuid,uuid,text),private.confirm_former_athlete_exit_ticket_v1(uuid) to authenticated;
create function public.prepare_former_athlete_exit_ticket_v1(p_team uuid,p_athlete uuid,p_status text) returns jsonb
language sql security invoker set search_path='' as $$select private.prepare_former_athlete_exit_ticket_v1(p_team,p_athlete,p_status)$$;
create function public.confirm_former_athlete_exit_ticket_v1(p_ticket uuid) returns jsonb
language sql security invoker set search_path='' as $$select private.confirm_former_athlete_exit_ticket_v1(p_ticket)$$;
revoke all on function public.prepare_former_athlete_exit_ticket_v1(uuid,uuid,text),public.confirm_former_athlete_exit_ticket_v1(uuid) from public,anon,authenticated;
grant execute on function public.prepare_former_athlete_exit_ticket_v1(uuid,uuid,text),public.confirm_former_athlete_exit_ticket_v1(uuid) to authenticated;
"""
out='-- Candidate only: apply after real catalog, exit/role/receipt/rollback and compatibility gates.\n'+body(s)+'\n\n'+body(t)+'\n\n'+invite+'\n'+wrappers
(root/'drafts/reviewed_exit_live_v1.sql').write_text(out)
