-- Install after scores and team_locations. Atomic wrappers preserve legacy RPCs.
begin;
create function public.create_training_diary_with_venue(p_request_id uuid,p_team_id uuid,p_athlete_id uuid,p_log_date date,p_detail text,p_metrics jsonb,p_scores jsonb,p_location_id uuid)
returns uuid language plpgsql security invoker set search_path='' as $$
declare existing uuid; saved uuid; venue uuid;
begin
 perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(p_request_id::text,0));
 select id,location_id into existing,venue from public.training_logs where id=p_request_id and team_id=p_team_id and athlete_id=p_athlete_id;
 saved:=public.create_training_diary_once_with_scores(p_request_id,p_team_id,p_athlete_id,p_log_date,p_detail,p_metrics,p_scores);
 if existing is not null then
  if venue is distinct from p_location_id then raise exception 'Request identity already used with different venue'; end if;
 else
  update public.training_logs set location_id=p_location_id where id=saved and team_id=p_team_id and athlete_id=p_athlete_id;
  if not found then raise exception 'Venue save failed'; end if;
 end if;
 return saved;
end $$;
create function public.edit_training_diary_with_venue(p_team_id uuid,p_athlete_id uuid,p_log_id uuid,p_log_date date,p_detail text,p_metrics jsonb,p_scores jsonb,p_location_id uuid)
returns uuid language plpgsql security invoker set search_path='' as $$
declare saved uuid;
begin
 saved:=public.edit_training_diary_with_scores(p_team_id,p_athlete_id,p_log_id,p_log_date,p_detail,p_metrics,p_scores);
 update public.training_logs set location_id=p_location_id where id=saved and team_id=p_team_id and athlete_id=p_athlete_id;
 if not found then raise exception 'Venue save failed'; end if;
 return saved;
end $$;
revoke all on function public.create_training_diary_with_venue(uuid,uuid,uuid,date,text,jsonb,jsonb,uuid),public.edit_training_diary_with_venue(uuid,uuid,uuid,date,text,jsonb,jsonb,uuid) from public,anon,authenticated;
grant execute on function public.create_training_diary_with_venue(uuid,uuid,uuid,date,text,jsonb,jsonb,uuid),public.edit_training_diary_with_venue(uuid,uuid,uuid,date,text,jsonb,jsonb,uuid) to authenticated;
commit;
