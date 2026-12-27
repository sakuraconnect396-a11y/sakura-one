-- REVIEW ONLY. No live application; current family table/RLS remains unchanged.
-- The coach can edit only course/days (not actual fees, age group, or attendance).
begin;
create or replace function public.get_coach_practice_week_v1(p_team_id uuid,p_athlete_id uuid)
returns jsonb language plpgsql stable security definer set search_path='' as $$
declare v_sid text:=auth.jwt()->>'session_id'; v_plan public.practice_week_090%rowtype;
begin
 if auth.uid() is null or coalesce(auth.jwt()->>'is_anonymous','false')='true'
 or v_sid is null or v_sid !~* '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
 or not public.is_team_coach(p_team_id)
 or not exists(select 1 from auth.sessions s where s.id::text=v_sid and s.user_id=auth.uid() and (s.not_after is null or s.not_after>now()))
 or not exists(select 1 from public.athletes a where a.team_id=p_team_id and a.id=p_athlete_id and a.status='active')
 then raise exception 'Access denied' using errcode='42501'; end if;
 select * into v_plan from public.practice_week_090 w where w.team_id=p_team_id and w.athlete_id=p_athlete_id;
 return jsonb_build_object('team_id',p_team_id,'athlete_id',p_athlete_id,'plan',case when found then jsonb_build_object('course',v_plan.course,'days',v_plan.days,'revision',v_plan.revision) else null end);
end $$;
revoke all on function public.get_coach_practice_week_v1(uuid,uuid) from public,anon,authenticated;
grant execute on function public.get_coach_practice_week_v1(uuid,uuid) to authenticated;

create or replace function public.save_coach_practice_week_v1(p_team_id uuid,p_athlete_id uuid,p_course text,p_days integer,p_expected_revision uuid,p_revision uuid)
returns jsonb language plpgsql security definer set search_path='' as $$
declare v_sid text:=auth.jwt()->>'session_id';v_plan public.practice_week_090%rowtype;v_allowed integer;v_found boolean;
begin
 -- Serialize entitlement changes against the same membership and athlete rows.
 if auth.uid() is null or coalesce(auth.jwt()->>'is_anonymous','false')='true'
 or v_sid is null or v_sid !~* '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
 then raise exception 'Access denied' using errcode='42501';end if;
 perform 1 from auth.sessions s where s.id::text=v_sid and s.user_id=auth.uid() and (s.not_after is null or s.not_after>now()) for share;
 if not found then raise exception 'Access denied' using errcode='42501';end if;
 perform 1 from public.team_members m where m.team_id=p_team_id and m.user_id=auth.uid() and m.role='coach' for share;
 if not found then raise exception 'Access denied' using errcode='42501';end if;
 perform 1 from public.athletes a where a.team_id=p_team_id and a.id=p_athlete_id and a.status='active' for update;
 if not found then raise exception 'Access denied' using errcode='42501';end if;
 if p_course is null or p_course not in ('weekly','free') or p_days is null or p_days not between 1 and 127
 or (p_course='weekly' and (p_days & (p_days-1))<>0) or p_revision is null or p_revision is not distinct from p_expected_revision
 then raise exception 'Invalid practice weekdays' using errcode='22023';end if;
 -- Same default as current family UI when an active site has no configured weekdays.
 select coalesce(bit_or(coalesce(nullif(l.practice_days,0),127)::integer),127)
 into v_allowed from public.athlete_locations a join public.team_locations l on l.team_id=a.team_id and l.id=a.location_id and l.is_active
 where a.team_id=p_team_id and a.athlete_id=p_athlete_id;
 if (p_days & ~v_allowed)<>0 then raise exception 'Weekday not available at assigned site' using errcode='22023';end if;
 select * into v_plan from public.practice_week_090 w where w.team_id=p_team_id and w.athlete_id=p_athlete_id for update;
 v_found:=found;
 if v_found and v_plan.revision=p_revision then
   if v_plan.course<>p_course or v_plan.days<>p_days then raise exception 'Revision conflict' using errcode='PT409';end if;
 elsif v_found then
   if v_plan.revision is distinct from p_expected_revision then raise exception 'Revision conflict' using errcode='PT409';end if;
   update public.practice_week_090 w set course=p_course,days=p_days,revision=p_revision
    where w.team_id=p_team_id and w.athlete_id=p_athlete_id and w.revision=p_expected_revision;
   if not found then raise exception 'Revision conflict' using errcode='PT409';end if;
 else
   if p_expected_revision is not null then raise exception 'Revision conflict' using errcode='PT409';end if;
   insert into public.practice_week_090(team_id,athlete_id,course,days,revision)
    values(p_team_id,p_athlete_id,p_course,p_days,p_revision) on conflict(team_id,athlete_id) do nothing;
   if not found then raise exception 'Revision conflict' using errcode='PT409';end if;
 end if;
 return public.get_coach_practice_week_v1(p_team_id,p_athlete_id);
end $$;
revoke all on function public.save_coach_practice_week_v1(uuid,uuid,text,integer,uuid,uuid) from public,anon,authenticated;
grant execute on function public.save_coach_practice_week_v1(uuid,uuid,text,integer,uuid,uuid) to authenticated;
commit;
