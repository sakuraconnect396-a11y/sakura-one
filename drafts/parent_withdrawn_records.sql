begin;

-- Keep coach and athlete-self access under the existing permissive policies.
-- A parent link alone must no longer grant access to withdrawn athletes' records.
create policy diary_read_withdrawal_guard on public.training_logs
as restrictive for select to authenticated using (
  public.is_team_coach(team_id) or exists (
    select 1 from public.athletes a
    where a.team_id=training_logs.team_id and a.id=training_logs.athlete_id
      and (a.user_id=auth.uid() or a.status is distinct from 'withdrawn')
  )
);

create policy competition_read_withdrawal_guard on public.competition_records
as restrictive for select to authenticated using (
  public.is_team_coach(team_id) or exists (
    select 1 from public.athletes a
    where a.team_id=competition_records.team_id and a.id=competition_records.athlete_id
      and (a.user_id=auth.uid() or a.status is distinct from 'withdrawn')
  )
);

commit;
