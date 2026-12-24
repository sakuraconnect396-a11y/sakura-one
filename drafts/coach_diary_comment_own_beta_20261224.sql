-- Add only own, diary-specific feedback for ordinary team coaches.
-- Existing assigned staff policies remain unchanged. Never expose prior comments
-- by other participants to additional coaches or widen general consultation.
begin;
do $$
begin
 if not exists(select 1 from pg_class c join pg_namespace n on n.oid=c.relnamespace
  where n.nspname='public' and c.relname='staff_feedback_040' and c.relrowsecurity)
  or (select count(*) from pg_policies where schemaname='public' and tablename='staff_feedback_040')<>3
  or not exists(select 1 from pg_policies where schemaname='public' and tablename='staff_feedback_040' and policyname='feedback_edit_040' and qual like '%author = auth.uid()%')
  or has_column_privilege('authenticated','public.staff_feedback_040','author','UPDATE')
  or has_column_privilege('authenticated','public.staff_feedback_040','author','INSERT')
  or has_table_privilege('anon','public.staff_feedback_040','SELECT')
 then raise exception 'Existing feedback security differs; stop and review';end if;
end $$;
-- SECURITY INVOKER expression uses already-authorized team roster and diary rows.
create policy diary_coach_own_comment_read_v1 on public.staff_feedback_040
for select to authenticated using (
 author=(select auth.uid()) and log_id is not null and public.is_team_coach(team_id)
 and not exists (select 1 from public.staff_permissions_040 p where p.team_id=staff_feedback_040.team_id and p.user_id=(select auth.uid()))
 and exists (select 1 from public.training_logs l join public.athletes a on a.team_id=l.team_id and a.id=l.athlete_id
 where l.id=staff_feedback_040.log_id and l.team_id=staff_feedback_040.team_id and l.athlete_id=staff_feedback_040.athlete_id and a.status='active')
);
create policy diary_coach_own_comment_add_v1 on public.staff_feedback_040
for insert to authenticated with check (
 author=(select auth.uid()) and log_id is not null and public.is_team_coach(team_id)
 and not exists (select 1 from public.staff_permissions_040 p where p.team_id=staff_feedback_040.team_id and p.user_id=(select auth.uid()))
 and exists (select 1 from public.training_logs l join public.athletes a on a.team_id=l.team_id and a.id=l.athlete_id
 where l.id=staff_feedback_040.log_id and l.team_id=staff_feedback_040.team_id and l.athlete_id=staff_feedback_040.athlete_id and a.status='active')
);
create policy diary_coach_own_comment_edit_v1 on public.staff_feedback_040
for update to authenticated using (
 author=(select auth.uid()) and log_id is not null and public.is_team_coach(team_id)
 and not exists (select 1 from public.staff_permissions_040 p where p.team_id=staff_feedback_040.team_id and p.user_id=(select auth.uid()))
 and exists (select 1 from public.training_logs l join public.athletes a on a.team_id=l.team_id and a.id=l.athlete_id
 where l.id=staff_feedback_040.log_id and l.team_id=staff_feedback_040.team_id and l.athlete_id=staff_feedback_040.athlete_id and a.status='active')
) with check (
 author=(select auth.uid()) and log_id is not null and public.is_team_coach(team_id)
 and not exists (select 1 from public.staff_permissions_040 p where p.team_id=staff_feedback_040.team_id and p.user_id=(select auth.uid()))
 and exists (select 1 from public.training_logs l join public.athletes a on a.team_id=l.team_id and a.id=l.athlete_id
 where l.id=staff_feedback_040.log_id and l.team_id=staff_feedback_040.team_id and l.athlete_id=staff_feedback_040.athlete_id and a.status='active')
);
commit;
