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
   'metrics',t.summary_metrics,'feedbackEnabled',t.feedback_enabled);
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

revoke all on function public.reflection_template_current_052(uuid,uuid,text),
 public.reflection_privacy_save_052(uuid,uuid,boolean,boolean,boolean,boolean) from public,anon,authenticated;
grant execute on function public.reflection_template_current_052(uuid,uuid,text),
 public.reflection_privacy_save_052(uuid,uuid,boolean,boolean,boolean,boolean),
 public.reflection_save_052(uuid,uuid,text,text,jsonb,boolean,bigint),
 public.reflection_add_feedback_052(uuid,uuid,text),
 public.reflection_settings_save_052(uuid,text,boolean,jsonb,text[],boolean,integer)
 to authenticated;
grant select on public.reflection_feedback_052 to authenticated;
commit;
