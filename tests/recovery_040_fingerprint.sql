select md5(jsonb_build_array(
 (select jsonb_agg(to_jsonb(t) order by team_id,athlete_id) from public.wellness_age_settings t),
 (select jsonb_agg(to_jsonb(t) order by team_id,athlete_id,user_id) from public.wellness_staff t),
 (select jsonb_agg(to_jsonb(t) order by team_id,user_id) from public.staff_permissions_040 t),
 (select jsonb_agg(to_jsonb(t) order by team_id,athlete_id,field) from public.wellness_preferences t),
 (select jsonb_agg(to_jsonb(t) order by team_id,athlete_id,recorded_on,field) from public.wellness_entries t),
 (select jsonb_agg(to_jsonb(t) order by id) from public.injury_entries t),
 (select jsonb_agg(to_jsonb(t) order by id) from public.health_access_history_040 t)
)::text);
