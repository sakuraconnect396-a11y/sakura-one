-- Internal routine; not exposed to clients until isolated verification.
begin;
create function private.reflection_write_052(p_team uuid,p_athlete uuid,p_period text,p_target text,p_answers jsonb,p_submit boolean,p_expected_revision bigint)
returns public.reflection_records_052 language plpgsql security invoker set search_path='' as $$
declare r public.reflection_records_052; t public.reflection_templates_052; cleaned jsonb;
begin
 if auth.uid() is null or private.development_self_038(p_team,p_athlete) is not true then raise exception 'Access denied'; end if;
 if p_submit is null or p_target is null or length(p_target) not between 1 and 200 or p_target<>btrim(p_target) then raise exception 'Invalid target'; end if;
 -- Event targets must match an existing team event and athlete attendance record.
 if p_period='monthly' then
  if p_target !~ '^[1-9][0-9]{3}-(0[1-9]|1[0-2])$' then raise exception 'Invalid month'; end if;
 elsif p_period='annual' then
  if p_target !~ '^[1-9][0-9]{3}$' then raise exception 'Invalid year'; end if;
 elsif p_period in ('competition','camp') then
  if p_target !~ '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$' then raise exception 'Invalid event ID'; end if;
  if not exists(select 1 from public.team_events e join public.event_attendance a on a.team_id=e.team_id and a.event_id=e.id where e.team_id=p_team and e.id=p_target::uuid and e.event_type=p_period and not e.cancelled and a.athlete_id=p_athlete) then raise exception 'Event unavailable'; end if;
 else raise exception 'Unsupported target'; end if;
 -- Do not race the overdue job with a submitted record.
 if p_submit then perform pg_advisory_xact_lock(hashtextextended(p_team::text||':'||p_period||':'||p_target,52)); end if;
 select * into r from public.reflection_records_052 where team_id=p_team and athlete_id=p_athlete and period=p_period and target_key=p_target for update;
 if found then
  if r.status not in ('draft','memo') or r.revision is distinct from p_expected_revision then raise exception 'Revision conflict' using errcode='40001'; end if;
  select * into strict t from public.reflection_templates_052 where team_id=p_team and id=r.template_id;
  if t.submission_mode='memo' and p_submit then raise exception 'Submission is disabled for memos' using errcode='22023'; end if;
  cleaned:=private.validate_reflection_answers_052(t.fields,p_answers,p_submit);
  if t.submission_mode='memo' and cleaned='{}'::jsonb then raise exception 'Memo is empty' using errcode='22023'; end if;
  update public.reflection_records_052 set answers=cleaned,status=case when t.submission_mode='memo' then 'memo' when p_submit then 'submitted' else 'draft' end,submitted_at=case when p_submit then now() else null end,updated_at=now(),revision=revision+1 where id=r.id returning * into r;
 else
  if p_expected_revision is not null then raise exception 'Revision conflict' using errcode='40001'; end if;
  select * into t from public.reflection_templates_052 where team_id=p_team and period=p_period order by version desc limit 1;
  if not found or not t.enabled then raise exception 'Reflection disabled'; end if;
  if t.submission_mode='memo' and p_submit then raise exception 'Submission is disabled for memos' using errcode='22023'; end if;
  cleaned:=private.validate_reflection_answers_052(t.fields,p_answers,p_submit);
  if t.submission_mode='memo' and cleaned='{}'::jsonb then raise exception 'Memo is empty' using errcode='22023'; end if;
  insert into public.reflection_records_052(team_id,athlete_id,template_id,period,target_key,answers,status,submitted_at) values(p_team,p_athlete,t.id,p_period,p_target,cleaned,case when t.submission_mode='memo' then 'memo' when p_submit then 'submitted' else 'draft' end,case when p_submit then now() else null end)
  on conflict(team_id,athlete_id,period,target_key) do nothing returning * into r;
  if not found then raise exception 'Revision conflict' using errcode='40001'; end if;
 end if;
 return r;
end $$;
revoke all on function private.reflection_write_052(uuid,uuid,text,text,jsonb,boolean,bigint) from public,anon,authenticated;
-- Public entry point; explicit ownership check before privileged internal write.
create function public.reflection_save_052(p_team uuid,p_athlete uuid,p_period text,p_target text,p_answers jsonb,p_submit boolean,p_expected_revision bigint)
returns jsonb language plpgsql security definer set search_path='' as $$
declare r public.reflection_records_052; t public.reflection_templates_052;
begin
 if auth.uid() is null or private.development_self_038(p_team,p_athlete) is not true then
  raise exception 'Access denied' using errcode='42501';
 end if;
 r:=private.reflection_write_052(p_team,p_athlete,p_period,p_target,p_answers,p_submit,p_expected_revision);
 select * into strict t from public.reflection_templates_052 where team_id=r.team_id and id=r.template_id;
 return to_jsonb(r)||jsonb_build_object('snapshot',jsonb_build_object('period',t.period,'enabled',t.enabled,'fields',t.fields,'submissionMode',t.submission_mode));
end $$;
-- Keep endpoint closed until isolated authorization and concurrency tests pass.
revoke all on function public.reflection_save_052(uuid,uuid,text,text,jsonb,boolean,bigint) from public,anon,authenticated;
commit;
