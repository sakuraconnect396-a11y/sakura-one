-- Draft only; apply after revision and sharing drafts in isolated DB.
begin;
create function public.reflection_load_052(p_team uuid,p_athlete uuid,p_period text,p_target text)
returns jsonb language sql stable security invoker set search_path='' as $$
 select to_jsonb(r)||jsonb_build_object('snapshot',jsonb_build_object('period',t.period,'enabled',t.enabled,'fields',t.fields,'submissionMode',t.submission_mode))
 from public.reflection_records_052 r join public.reflection_templates_052 t on t.team_id=r.team_id and t.id=r.template_id
 where auth.uid() is not null and r.team_id=p_team and r.athlete_id=p_athlete and r.period=p_period and r.target_key=p_target
$$;
create function public.reflection_history_052(p_team uuid,p_athlete uuid)
returns jsonb language sql stable security invoker set search_path='' as $$
 select coalesce(jsonb_agg(to_jsonb(r)||jsonb_build_object('snapshot',jsonb_build_object('period',t.period,'enabled',t.enabled,'fields',t.fields,'submissionMode',t.submission_mode)) order by coalesce(r.submitted_at,r.updated_at) desc,r.id),'[]'::jsonb)
 from public.reflection_records_052 r join public.reflection_templates_052 t on t.team_id=r.team_id and t.id=r.template_id
 where auth.uid() is not null and r.team_id=p_team and r.athlete_id=p_athlete and r.status in ('submitted','memo')
$$;
revoke all on function public.reflection_load_052(uuid,uuid,text,text),public.reflection_history_052(uuid,uuid) from public,anon,authenticated;
grant execute on function public.reflection_load_052(uuid,uuid,text,text),public.reflection_history_052(uuid,uuid) to authenticated;
commit;
