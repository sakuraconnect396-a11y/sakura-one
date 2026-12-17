-- Apply after 0.40. No backfill, no new direct column privileges and no changes to
-- the disclosure rules for diary_fatigue. Use the existing session RPC transaction.
begin;
create function private.save_diary_fatigue_v1(t uuid,a uuid,l uuid,score int,verify_only boolean)
returns void language plpgsql security definer set search_path='' as $$
begin
 if auth.uid() is null or not private.development_self_038(t,a) then
  raise exception 'Only the athlete can save pre-training fatigue' using errcode='42501';
 end if;
 if verify_only is null or score not between 1 and 10 then
  raise exception 'Invalid pre-training fatigue' using errcode='22023';
 end if;
 if verify_only then
  perform 1 from public.training_logs where id=l and team_id=t and athlete_id=a
    and fatigue is not distinct from score for update;
  if not found then raise exception 'Request identity already used with a different session'; end if;
 else
  update public.training_logs set fatigue=score where id=l and team_id=t and athlete_id=a;
  if not found then raise exception 'Session save failed'; end if;
 end if;
end $$;
revoke all on function private.save_diary_fatigue_v1(uuid,uuid,uuid,int,boolean) from public,anon,authenticated;
grant execute on function private.save_diary_fatigue_v1(uuid,uuid,uuid,int,boolean) to authenticated;

create or replace function public.save_training_session_039(
 p_request_id uuid,p_team_id uuid,p_athlete_id uuid,p_log_date date,p_detail text,p_metrics jsonb,p_scores jsonb,
 p_location_id uuid,p_environment jsonb,p_session_kind text,p_duration int,p_edit boolean
) returns uuid language plpgsql security invoker set search_path='' as $$
declare previous_kind text; previous_duration int; saved uuid; had_row boolean; fatigue_value numeric;
begin
 if p_edit is null or not private.development_self_038(p_team_id,p_athlete_id)
 then raise exception 'Only the athlete can save a session' using errcode='42501'; end if;
 if p_scores is null or jsonb_typeof(p_scores)<>'object'
 then raise exception 'Invalid scores' using errcode='22023'; end if;
 if p_scores ? 'fatigue' and jsonb_typeof(p_scores->'fatigue')<>'null' then
  if jsonb_typeof(p_scores->'fatigue')<>'number'
  then raise exception 'Invalid pre-training fatigue' using errcode='22023'; end if;
  fatigue_value:=(p_scores->>'fatigue')::numeric;
  if fatigue_value not between 1 and 10 or fatigue_value<>trunc(fatigue_value)
  then raise exception 'Invalid pre-training fatigue' using errcode='22023'; end if;
 end if;
 if p_duration<0 or p_duration>1440 or (p_session_kind='rest' and
  (p_duration is distinct from 0 or coalesce((p_scores->>'distance_km')::numeric,0)<>0 or p_scores->>'intensity' is not null))
 then raise exception 'Invalid training duration or rest entry' using errcode='22023'; end if;
 perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(p_request_id::text,0));
 select session_kind,duration_minutes into previous_kind,previous_duration
 from public.training_logs where id=p_request_id and team_id=p_team_id and athlete_id=p_athlete_id;
 had_row:=found;
 if p_edit then
  saved:=public.edit_training_diary_with_environment(p_team_id,p_athlete_id,p_request_id,p_log_date,p_detail,p_metrics,p_scores-'fatigue',p_location_id,p_environment);
 else
  saved:=public.create_training_diary_with_environment(p_request_id,p_team_id,p_athlete_id,p_log_date,p_detail,p_metrics,p_scores-'fatigue',p_location_id,p_environment);
 end if;
 if had_row and not p_edit then
  if previous_kind is distinct from p_session_kind or previous_duration is distinct from p_duration
  then raise exception 'Request identity already used with a different session'; end if;
 else
  update public.training_logs set session_kind=p_session_kind,duration_minutes=p_duration
  where id=saved and team_id=p_team_id and athlete_id=p_athlete_id;
  if not found then raise exception 'Session save failed'; end if;
 end if;
 if p_scores ? 'fatigue' then
  perform private.save_diary_fatigue_v1(p_team_id,p_athlete_id,saved,fatigue_value::int,had_row and not p_edit);
 end if;
 return saved;
end $$;
revoke all on function public.save_training_session_039(uuid,uuid,uuid,date,text,jsonb,jsonb,uuid,jsonb,text,int,boolean) from public,anon,authenticated;
grant execute on function public.save_training_session_039(uuid,uuid,uuid,date,text,jsonb,jsonb,uuid,jsonb,text,int,boolean) to authenticated;

commit;
