-- Isolated candidate. The existing practice preference row is the single
-- shared source of truth for athlete and linked guardian. No fee rows change.
begin;
alter table public.practice_week_090 add column age_band text
  check(age_band in ('elementary','secondary_plus'));
grant update(age_band) on public.practice_week_090 to authenticated;
-- Existing authenticated INSERT/SELECT and family_week RLS remain unchanged.
-- Align old catalog policies with the parent-only fee visibility already
-- present in the beta; additionally require a current link for fee catalog.
alter policy fee_settings_member on public.athlete_fee_settings using (
 exists(select 1 from public.team_members m join public.parent_links p
   on p.team_id=m.team_id and p.parent_user_id=m.user_id
   where m.user_id=auth.uid() and m.role='parent' and m.team_id=athlete_fee_settings.team_id
     and p.athlete_id=athlete_fee_settings.athlete_id)
);
alter policy monthly_fees_member_read on public.monthly_fees using (
 exists(select 1 from public.team_members m join public.parent_links p
   on p.team_id=m.team_id and p.parent_user_id=m.user_id
   where m.user_id=auth.uid() and m.role='parent' and m.team_id=monthly_fees.team_id
     and p.athlete_id=monthly_fees.athlete_id)
);
alter policy fee_courses_member on public.fee_courses using (
 active and exists(select 1 from public.team_members m join public.parent_links p
   on p.team_id=m.team_id and p.parent_user_id=m.user_id
   where m.user_id=auth.uid() and m.role='parent' and m.team_id=fee_courses.team_id)
);
alter policy fee_deadlines_member on public.fee_deadlines using (
 exists(select 1 from public.team_members m join public.parent_links p
   on p.team_id=m.team_id and p.parent_user_id=m.user_id
   where m.user_id=auth.uid() and m.role='parent' and m.team_id=fee_deadlines.team_id)
);
-- Coach billing settings need only the family's selected course/category, not
-- weekday details or private records. Limit the read to their active athlete.
create function public.get_family_course_preference_for_coach_v1(
 p_team_id uuid,p_athlete_id uuid)
returns jsonb language plpgsql stable security definer set search_path='' as $$
begin
 if auth.uid() is null or not coalesce(public.is_team_coach(p_team_id),false) then
  raise exception 'Access denied' using errcode='42501';
 end if;
 return (select jsonb_build_object('course',w.course,'age_band',w.age_band)
  from public.practice_week_090 w join public.athletes a on a.team_id=w.team_id and a.id=w.athlete_id
  where w.team_id=p_team_id and w.athlete_id=p_athlete_id and a.status='active');
end;
$$;
revoke all on function public.get_family_course_preference_for_coach_v1(uuid,uuid) from public,anon,authenticated;
grant execute on function public.get_family_course_preference_for_coach_v1(uuid,uuid) to authenticated;
commit;
