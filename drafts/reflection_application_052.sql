-- 0.52 application boundary; isolated validation only, never apply to production from this draft.
begin;

-- Configuration for a new entry. Historical records always use their original snapshot.
-- Coaches must pass NULL for athlete ID to manage the team's settings.
create function public.reflection_template_current_052(p_team uuid,p_athlete uuid,p_period text)
returns jsonb language plpgsql stable security definer set search_path='' as $$
declare coach boolean; t public.reflection_templates_052;
begin
 if auth.uid() is null then raise exception 'Access denied' using errcode='42501'; end if;
 coach := p_athlete is null and public.is_team_coach(p_team) is true;
 if not coach and private.development_self_038(p_team,p_athlete) is not true then
  raise exception 'Access denied' using errcode='42501';
 end if;
 if p_period is null or p_period not in ('monthly','annual','competition','camp') then
  raise exception 'Invalid period' using errcode='22023';
 end if;
 select * into t from public.reflection_templates_052 where team_id=p_team and period=p_period
 order by version desc limit 1;
 if not found or (not coach and not t.enabled) then return null; end if;
 return jsonb_build_object('period',t.period,'version',t.version,'enabled',t.enabled,'fields',t.fields,
   'metrics',t.summary_metrics,'feedbackEnabled',t.feedback_enabled,'submissionMode',t.submission_mode);
end $$;

-- Keep keys immutable; do not grant table-wide UPDATE merely to support a REST upsert.
create function public.reflection_privacy_save_052(p_team uuid,p_athlete uuid,p_monthly boolean,
 p_annual boolean,p_competition boolean,p_camp boolean)
returns boolean language plpgsql security invoker set search_path='' as $$
begin
 if auth.uid() is null or private.development_self_038(p_team,p_athlete) is not true then
  raise exception 'Access denied' using errcode='42501';
 end if;
 insert into public.reflection_privacy_052(team_id,athlete_id,monthly,annual,competition,camp)
 values(p_team,p_athlete,p_monthly,p_annual,p_competition,p_camp)
 on conflict(team_id,athlete_id) do update set monthly=excluded.monthly,annual=excluded.annual,
 competition=excluded.competition,camp=excluded.camp;
 return true;
end $$;

-- Dashboard reports presence of a submitted record; it never exposes drafts.
create function public.reflection_coach_status_052(p_team uuid,p_period text,p_target text)
returns table(athlete_id uuid,submitted boolean)
language plpgsql stable security invoker set search_path='' as $$
declare target_event uuid; config jsonb;
begin
 if auth.uid() is null or public.is_team_coach(p_team) is not true then
  raise exception 'Access denied' using errcode='42501';
 end if;
 if p_period='monthly' and p_target ~ '^[1-9][0-9]{3}-(0[1-9]|1[0-2])$' then null;
 elsif p_period='annual' and p_target ~ '^[1-9][0-9]{3}$' then null;
 elsif p_period in ('competition','camp') and p_target ~ '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$' then
  target_event:=p_target::uuid;
 else raise exception 'Invalid target' using errcode='22023';
 end if;
 config:=public.reflection_template_current_052(p_team,null,p_period);
 if config->'enabled' is distinct from 'true'::jsonb or config->>'submissionMode' is distinct from 'submission' then return; end if;
 return query select s.athlete_id,exists(
  select 1 from public.reflection_records_052 r where r.team_id=p_team and r.athlete_id=s.athlete_id
  and r.period=p_period and r.target_key=p_target and r.status='submitted'
 )
 from public.reflection_coach_assignments_052 s join public.athletes a
 on a.team_id=s.team_id and a.id=s.athlete_id and a.status='active'
 where s.team_id=p_team and s.coach_id=auth.uid()
 and (target_event is null or exists(
  select 1 from public.team_events e join public.event_attendance ea on ea.team_id=e.team_id and ea.event_id=e.id
  where e.team_id=p_team and e.id=target_event and e.event_type=p_period and not e.cancelled and ea.athlete_id=s.athlete_id
 ))
 order by s.athlete_id;
end $$;

revoke all on function public.reflection_template_current_052(uuid,uuid,text),
 public.reflection_privacy_save_052(uuid,uuid,boolean,boolean,boolean,boolean),
 public.reflection_coach_status_052(uuid,text,text) from public,anon,authenticated;
grant execute on function public.reflection_template_current_052(uuid,uuid,text),
 public.reflection_privacy_save_052(uuid,uuid,boolean,boolean,boolean,boolean),
 public.reflection_coach_status_052(uuid,text,text),
 public.reflection_save_052(uuid,uuid,text,text,jsonb,boolean,bigint),
 public.reflection_add_feedback_052(uuid,uuid,text),
 public.reflection_settings_save_052(uuid,text,boolean,jsonb,text[],boolean,integer,text)
 to authenticated;
grant select on public.reflection_feedback_052 to authenticated;
commit;
