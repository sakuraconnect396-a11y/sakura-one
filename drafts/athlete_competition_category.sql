-- Staging draft only. Existing athlete RLS restricts writes to team coaches.
begin;
alter table public.athletes add column competition_category text
 check (competition_category in ('male','female'));
-- Null means unclassified; never infer from names.
grant select(competition_category), insert(competition_category), update(competition_category) on public.athletes to authenticated;
commit;
