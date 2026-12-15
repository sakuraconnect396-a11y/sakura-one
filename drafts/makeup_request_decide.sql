-- Draft: apply after schema and submit SQL in isolated test environment only.
begin;
create function sakura_private.decide_makeup(p_team uuid,p_request uuid,p_approve boolean)
returns text language plpgsql security definer set search_path='' as $$
declare r public.makeup_requests%rowtype; result_status text;
begin
 if auth.uid() is null or not coalesce(public.is_team_coach(p_team),false) then raise exception 'Access denied'; end if;
 if p_approve is null then raise exception 'Decision required'; end if;
 select * into r from public.makeup_requests where team_id=p_team and id=p_request for update;
 if not found or r.status<>'pending' then raise exception 'No pending request'; end if;
 if p_approve then
  perform 1 from public.athletes where team_id=p_team and id=r.athlete_id and status='active' for update;
  if not found then raise exception 'Inactive athlete'; end if;
  perform 1 from public.team_events where team_id=p_team and id=r.source_event_id and event_type='practice' and not cancelled and attendance_required for update;
  if not found then raise exception 'Invalid source'; end if;
  perform 1 from public.team_events where team_id=p_team and id=r.target_event_id and event_type in ('practice','makeup') and not cancelled and attendance_required and event_date >= (now() at time zone 'Asia/Tokyo')::date for update;
  if not found then raise exception 'Invalid target'; end if;
  perform 1 from public.event_attendance where team_id=p_team and event_id=r.source_event_id and athlete_id=r.athlete_id and status='absent' for update;
  if not found then raise exception 'Absence required'; end if;
  insert into public.event_attendance(team_id,event_id,athlete_id,status,updated_by)
  values(p_team,r.target_event_id,r.athlete_id,'attending',auth.uid())
  on conflict do nothing;
  if not found then raise exception 'Already assigned to target'; end if;
  result_status:='approved';
 else
  result_status:='rejected';
 end if;
 update public.makeup_requests set status=result_status,decided_by=auth.uid(),decided_at=now() where id=r.id and team_id=p_team;
 insert into public.notifications(team_id,user_id,notification_type,title,body,reference_id)
 select distinct p_team,m.user_id,'attendance',case when p_approve then '振替申請が承認されました' else '振替申請が否認されました' end,'振替申請の結果をご確認ください。',r.id
 from public.team_members m join public.athletes a on a.team_id=m.team_id and a.id=r.athlete_id
 where m.team_id=p_team and (m.user_id=a.user_id or exists(select 1 from public.parent_links l where l.team_id=p_team and l.athlete_id=r.athlete_id and l.parent_user_id=m.user_id));
 -- Earlier checks can predate a lock wait. Reject the whole transaction,
 -- including attendance and notification writes, if access was withdrawn.
 if not coalesce(public.is_team_coach(p_team),false) then
  raise exception 'Access denied';
 end if;
 return result_status;
end $$;
revoke all on function sakura_private.decide_makeup(uuid,uuid,boolean) from public,anon,authenticated;
grant execute on function sakura_private.decide_makeup(uuid,uuid,boolean) to authenticated;
create function public.decide_makeup_request(p_team uuid,p_request uuid,p_approve boolean)
returns text language sql security invoker set search_path='' as $$
 select sakura_private.decide_makeup(p_team,p_request,p_approve)
$$;
revoke all on function public.decide_makeup_request(uuid,uuid,boolean) from public,anon,authenticated;
grant execute on function public.decide_makeup_request(uuid,uuid,boolean) to authenticated;
commit;
