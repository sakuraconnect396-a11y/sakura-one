-- Draft only; apply after athlete development helpers in isolated DB.
begin;
create table public.reflection_privacy_052 (
 team_id uuid not null,
 athlete_id uuid not null,
 monthly boolean not null default false,
 annual boolean not null default false,
 competition boolean not null default false,
 camp boolean not null default false,
 primary key(team_id,athlete_id),
 foreign key(team_id,athlete_id) references public.athletes(team_id,id) on delete cascade
);
alter table public.reflection_privacy_052 enable row level security;
revoke all on public.reflection_privacy_052 from public,anon,authenticated;
grant select,insert on public.reflection_privacy_052 to authenticated;
grant update(monthly,annual,competition,camp) on public.reflection_privacy_052 to authenticated;
create policy reflection_privacy_self_read on public.reflection_privacy_052 for select to authenticated using (auth.uid() is not null and private.development_self_038(team_id,athlete_id));
create policy reflection_privacy_self_insert on public.reflection_privacy_052 for insert to authenticated with check (auth.uid() is not null and private.development_self_038(team_id,athlete_id));
create policy reflection_privacy_self_update on public.reflection_privacy_052 for update to authenticated using (auth.uid() is not null and private.development_self_038(team_id,athlete_id)) with check (auth.uid() is not null and private.development_self_038(team_id,athlete_id));
-- Parent record access remains denied until verified parent linkage policy is added.
commit;
