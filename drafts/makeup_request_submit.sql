-- Apply only after makeup_requests_schema.sql in isolated test database.
begin;
create schema if not exists sakura_private;
revoke all on schema sakura_private from public, anon;
grant usage on schema sakura_private to authenticated;
create function sakura_private.check_makeup_events(p_team uuid,p_athlete uuid,p_source uuid,p_target uuid)
returns void language plpgsql security invoker set search_path='' as $$
begin
 if not exists(
  select 1 from public.team_events e where e.team_id=p_team and e.id=p_source
  and e.event_type='practice' and not e.cancelled and e.attendance_required
 ) then raise exception 'Absence required'; end if;
 if not exists(select 1 from public.team_events e where e.team_id=p_team and e.id=p_target and e.event_type in ('practice','makeup') and not e.cancelled and e.attendance_required and e.event_date >= (now() at time zone 'Asia/Tokyo')::date) then raise exception 'Invalid target'; end if;
 if exists(select 1 from public.event_attendance a where a.team_id=p_team and a.event_id=p_target and a.athlete_id=p_athlete) then raise exception 'Already assigned to target'; end if;
end $$;
revoke all on function sakura_private.check_makeup_events(uuid,uuid,uuid,uuid) from public,anon,authenticated;

create function sakura_private.submit_makeup(p_team uuid,p_athlete uuid,p_source uuid,p_target uuid)
returns uuid language plpgsql security definer set search_path='' as $$
declare rid uuid;
begin
 if auth.uid() is null or not coalesce(public.can_manage_attendance(p_team,p_athlete),false) then
  raise exception 'Access denied';
 end if;
 if p_source is null or p_target is null or p_source=p_target then raise exception 'Invalid event'; end if;
 perform 1 from public.event_attendance a
 where a.team_id=p_team and a.athlete_id=p_athlete and a.event_id=p_source and a.status='absent'
 for update of a;
 if not found then raise exception 'Absence required'; end if;
 perform sakura_private.check_makeup_events(p_team,p_athlete,p_source,p_target);
 insert into public.makeup_requests(team_id,athlete_id,source_event_id,target_event_id,requested_by)
 values(p_team,p_athlete,p_source,p_target,auth.uid()) returning id into rid;
 insert into public.notifications(team_id,user_id,notification_type,title,body,reference_id)
 select p_team,m.user_id,'attendance','振替希望の連絡','振替申請をご確認ください。',rid
 from public.team_members m where m.team_id=p_team and m.role='coach';
 -- Earlier checks can predate a lock wait. Reject the whole transaction,
 -- including attendance and notification writes, if access was withdrawn.
 if not coalesce(public.can_manage_attendance(p_team,p_athlete),false) then
  raise exception 'Access denied';
 end if;
 -- A cancellation or target assignment can commit while notifications wait.
 perform sakura_private.check_makeup_events(p_team,p_athlete,p_source,p_target);
 return rid;
end $$;
revoke all on function sakura_private.submit_makeup(uuid,uuid,uuid,uuid) from public,anon,authenticated;
grant execute on function sakura_private.submit_makeup(uuid,uuid,uuid,uuid) to authenticated;
create function public.submit_makeup_request(p_team uuid,p_athlete uuid,p_source uuid,p_target uuid)
returns uuid language sql security invoker set search_path='' as $$
 select sakura_private.submit_makeup(p_team,p_athlete,p_source,p_target)
$$;
revoke all on function public.submit_makeup_request(uuid,uuid,uuid,uuid) from public,anon,authenticated;
grant execute on function public.submit_makeup_request(uuid,uuid,uuid,uuid) to authenticated;
commit;
