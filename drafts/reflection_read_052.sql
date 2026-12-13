-- Apply only after reflection_storage_052.sql in isolated verification.
begin;
grant select on public.reflection_records_052 to authenticated;
create policy reflection_self_read_052 on public.reflection_records_052
 for select to authenticated using (
 auth.uid() is not null and public.is_team_member(team_id)
 and exists(select 1 from public.athletes a where a.team_id=reflection_records_052.team_id
 and a.id=reflection_records_052.athlete_id and a.user_id=auth.uid() and a.status='active')
 );
-- Template history is readable only through an athlete's own visible record.
grant select on public.reflection_templates_052 to authenticated;
create policy reflection_template_history_052 on public.reflection_templates_052
 for select to authenticated using (
 exists(select 1 from public.reflection_records_052 r where r.team_id=reflection_templates_052.team_id
 and r.template_id=reflection_templates_052.id)
 );
-- No write grants, coach or parent policies yet.
commit;
