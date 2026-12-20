-- Sunday = bit 0, Saturday = bit 6. NULL keeps existing sites unrestricted.
alter table public.team_locations add column practice_days smallint
 check (practice_days between 1 and 127);
grant select(practice_days),update(practice_days) on public.team_locations to authenticated;
notify pgrst, 'reload schema';
