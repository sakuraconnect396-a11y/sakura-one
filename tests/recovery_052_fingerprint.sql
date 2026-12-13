-- Hash only the synthetic feature rows in a deterministic order.
select md5(jsonb_build_array(
 (select jsonb_agg(to_jsonb(t) order by id) from public.reflection_templates_052 t),
 (select jsonb_agg(to_jsonb(t) order by id) from public.reflection_records_052 t),
 (select jsonb_agg(to_jsonb(t) order by id) from public.reflection_feedback_052 t),
 (select jsonb_agg(to_jsonb(t) order by team_id,athlete_id) from public.reflection_privacy_052 t),
 (select jsonb_agg(to_jsonb(t) order by team_id,athlete_id,coach_id) from public.reflection_coach_assignments_052 t),
 (select jsonb_agg(to_jsonb(t) order by team_id,user_id) from private.reflection_assignment_managers_052 t),
 (select jsonb_agg(to_jsonb(t) order by team_id,period,target_key) from private.reflection_deadlines_052 t),
 (select jsonb_agg(to_jsonb(t) order by team_id,period,target_key,athlete_id) from private.reflection_reminder_history_052 t),
 (select jsonb_agg(to_jsonb(t) order by id) from public.notifications t where title='振り返りが未提出です'),
 (select jsonb_agg(to_jsonb(t) order by id) from public.team_notes_052 t),
 (select jsonb_agg(to_jsonb(t) order by id) from private.team_polls_052 t),
 (select jsonb_agg(to_jsonb(t) order by poll_id,voter) from private.team_ballots_052 t),
 (select jsonb_agg(to_jsonb(t) order by id) from private.team_messages_052 t)
)::text);
