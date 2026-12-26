-- Candidate for the reviewed legacy catalog ONLY. Never replay on beta.
begin;
set local lock_timeout = '2s';
set local search_path = public, pg_catalog;
lock table public.athlete_fee_settings, public.fee_courses, public.fee_deadlines,
  public.monthly_fees in share row exclusive mode;
do $guard$
begin
 if exists (
   select 1 from (values
    ('monthly_fees','monthly_fees_member_read','can_manage_attendance(team_id, athlete_id)'),
    ('athlete_fee_settings','fee_settings_member','can_manage_attendance(team_id, athlete_id)'),
    ('fee_courses','fee_courses_member','(is_team_member(team_id) AND (active = true))'),
    ('fee_deadlines','fee_deadlines_member','is_team_member(team_id)')
   ) as expected(tab,pol,expr)
   where not exists (
    select from pg_catalog.pg_policies p join pg_catalog.pg_tables t using(schemaname,tablename)
    where p.schemaname='public' and p.tablename=tab and p.policyname=pol
      and p.cmd='SELECT' and p.permissive='PERMISSIVE' and p.roles='{authenticated}'
      and p.qual=expr and t.rowsecurity
   ) or exists (
    select from pg_catalog.pg_policies p where p.schemaname='public'
      and p.tablename=tab and p.policyname='v1_fee_read_guard'
   )
 ) then raise exception 'Unexpected fee policies or guard already installed'; end if;
end $guard$;

-- Intersect existing rules. Never extend access to inactive or unrelated children.
create policy v1_fee_read_guard on public.monthly_fees as restrictive for select to authenticated
 using (public.is_team_coach(team_id) or exists (
  select from public.team_members m join public.parent_links p
    on p.team_id=m.team_id and p.parent_user_id=m.user_id
  where m.user_id=auth.uid() and m.role='parent' and m.team_id=monthly_fees.team_id
    and p.athlete_id=monthly_fees.athlete_id));
create policy v1_fee_read_guard on public.athlete_fee_settings as restrictive for select to authenticated
 using (public.is_team_coach(team_id) or exists (
  select from public.team_members m join public.parent_links p
    on p.team_id=m.team_id and p.parent_user_id=m.user_id
  where m.user_id=auth.uid() and m.role='parent' and m.team_id=athlete_fee_settings.team_id
    and p.athlete_id=athlete_fee_settings.athlete_id));
create policy v1_fee_read_guard on public.fee_courses as restrictive for select to authenticated
 using (public.is_team_coach(team_id) or exists (
  select from public.team_members m join public.parent_links p
    on p.team_id=m.team_id and p.parent_user_id=m.user_id
  where m.user_id=auth.uid() and m.role='parent' and m.team_id=fee_courses.team_id));
create policy v1_fee_read_guard on public.fee_deadlines as restrictive for select to authenticated
 using (public.is_team_coach(team_id) or exists (
  select from public.team_members m join public.parent_links p
    on p.team_id=m.team_id and p.parent_user_id=m.user_id
  where m.user_id=auth.uid() and m.role='parent' and m.team_id=fee_deadlines.team_id));
commit;
