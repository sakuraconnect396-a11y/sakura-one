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
-- Apply after reflection_revision_052. Private helper reads only a boolean,
-- because the privacy table intentionally has no parent SELECT policy.
create function private.reflection_parent_read_052(t uuid,a uuid,p text)
returns boolean language sql stable security definer set search_path='' as $$
 select auth.uid() is not null and exists(
 select 1 from public.parent_links l
 join public.team_members m on m.team_id=l.team_id and m.user_id=l.parent_user_id
 join public.athletes x on x.team_id=l.team_id and x.id=l.athlete_id
 join public.reflection_privacy_052 s on s.team_id=l.team_id and s.athlete_id=l.athlete_id
 where l.team_id=t and l.athlete_id=a and l.parent_user_id=auth.uid()
 and m.role='parent' and x.status='active'
 and case p when 'monthly' then s.monthly when 'annual' then s.annual
 when 'competition' then s.competition when 'camp' then s.camp else false end)
$$;
revoke all on function private.reflection_parent_read_052(uuid,uuid,text) from public,anon,authenticated;
grant execute on function private.reflection_parent_read_052(uuid,uuid,text) to authenticated;
create policy reflection_parent_read_052 on public.reflection_records_052
 for select to authenticated using(status='submitted' and private.reflection_parent_read_052(team_id,athlete_id,period));
commit;
