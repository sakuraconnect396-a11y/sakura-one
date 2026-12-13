-- Draft only; apply after sharing and revision drafts in isolated environment.
begin;
alter table public.reflection_templates_052 add column feedback_enabled boolean not null default false;
create table public.reflection_feedback_052 (
 id uuid primary key default gen_random_uuid(),
 team_id uuid not null,
 record_id uuid not null,
 coach_id uuid not null references auth.users(id),
 body text not null check(char_length(btrim(body)) between 1 and 10000),
 created_at timestamptz not null default now(),
 foreign key(team_id,record_id) references public.reflection_records_052(team_id,id)
);
alter table public.reflection_feedback_052 enable row level security;
revoke all on public.reflection_feedback_052 from public,anon,authenticated;
create index reflection_feedback_record_052 on public.reflection_feedback_052(team_id,record_id,created_at);
create function private.reflection_add_feedback_052(p_team uuid,p_record uuid,p_body text)
returns uuid language plpgsql security invoker set search_path='' as $$
declare new_id uuid;
begin
 if auth.uid() is null or public.is_team_coach(p_team) is not true then raise exception 'Access denied'; end if;
 if p_body is null or char_length(btrim(p_body)) not between 1 and 10000 then raise exception 'Invalid feedback'; end if;
 insert into public.reflection_feedback_052(team_id,record_id,coach_id,body)
 select r.team_id,r.id,auth.uid(),btrim(p_body)
 from public.reflection_records_052 r
 join public.reflection_coach_assignments_052 s on s.team_id=r.team_id and s.athlete_id=r.athlete_id and s.coach_id=auth.uid()
 join public.athletes a on a.team_id=r.team_id and a.id=r.athlete_id and a.status='active'
 join lateral (select t.feedback_enabled,t.enabled from public.reflection_templates_052 t where t.team_id=r.team_id and t.period=r.period order by t.version desc limit 1) cfg on cfg.feedback_enabled and cfg.enabled
 where r.team_id=p_team and r.id=p_record and r.status='submitted'
 returning id into new_id;
 if not found then raise exception 'Feedback unavailable'; end if;
 return new_id;
end $$;
revoke all on function private.reflection_add_feedback_052(uuid,uuid,text) from public,anon,authenticated;
-- No client grants until RPC and authorization tests are complete.
create function public.reflection_add_feedback_052(p_team uuid,p_record uuid,p_body text)
returns uuid language plpgsql security definer set search_path='' as $$
begin
 if auth.uid() is null or public.is_team_coach(p_team) is not true then
  raise exception 'Access denied' using errcode='42501';
 end if;
 return private.reflection_add_feedback_052(p_team,p_record,p_body);
end $$;
revoke all on function public.reflection_add_feedback_052(uuid,uuid,text) from public,anon,authenticated;
-- Existing comments remain intact when feedback is disabled.
-- Read access follows the record's visibility, excluding parents until explicitly specified.
create policy reflection_feedback_read_052 on public.reflection_feedback_052
 for select to authenticated using (exists (
 select 1 from public.reflection_records_052 r
 where r.team_id=reflection_feedback_052.team_id and r.id=reflection_feedback_052.record_id
 and (private.development_self_038(r.team_id,r.athlete_id) or public.is_team_coach(r.team_id))
 ));
-- No SELECT grant until isolated tests pass.
-- Versioned coach settings; never update an existing template.
create function public.reflection_settings_save_052(p_team uuid,p_period text,p_enabled boolean,p_fields jsonb,p_metrics text[],p_feedback boolean,p_expected_version integer,p_submission_mode text default 'submission')
returns integer language plpgsql security definer set search_path='' as $$
declare v integer; f jsonb;
begin
 if auth.uid() is null or public.is_team_coach(p_team) is not true then raise exception 'Access denied' using errcode='42501'; end if;
 if p_submission_mode is null or p_submission_mode not in ('submission','memo') or p_period is null or p_period not in ('monthly','annual','competition','camp') or p_enabled is null or p_feedback is null or p_metrics is null or jsonb_typeof(p_fields) is distinct from 'array' then raise exception 'Invalid settings'; end if;
 if jsonb_array_length(p_fields)>50 then raise exception 'Too many fields'; end if;
 perform private.validate_reflection_answers_052(p_fields,'{}'::jsonb,false);
 for f in select value from jsonb_array_elements(p_fields) loop
  if jsonb_typeof(f->'label') is distinct from 'string' or char_length(btrim(f->>'label')) not between 1 and 120 then raise exception 'Invalid field label'; end if;
 end loop;
 perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(p_team::text||':'||p_period,0));
 select coalesce(max(version),0) into v from public.reflection_templates_052 where team_id=p_team and period=p_period;
 if v is distinct from p_expected_version then raise exception 'Version conflict' using errcode='40001'; end if;
 insert into public.reflection_templates_052(team_id,period,version,enabled,fields,summary_metrics,feedback_enabled,submission_mode)
 values(p_team,p_period,v+1,p_enabled,p_fields,p_metrics,p_feedback,p_submission_mode);
 return v+1;
end $$;
revoke all on function public.reflection_settings_save_052(uuid,text,boolean,jsonb,text[],boolean,integer,text) from public,anon,authenticated;
commit;
