begin;
create table public.staff_operations_045 (
 id uuid primary key default gen_random_uuid(),
 team_id uuid not null references public.teams(id),
 kind text not null check(kind in ('shift','handover','external')),
 happened_on date not null,
 subject text not null check(length(btrim(subject)) between 1 and 100),
 note text not null default '' check(length(note)<=1000),
 minutes integer check(minutes between 1 and 1440),
 compensation_yen integer check(compensation_yen between 0 and 10000000),
 voided boolean not null default false,
 check ((kind='shift' and minutes is not null)
     or (kind<>'shift' and minutes is null and compensation_yen is null))
);
create index staff_operations_list_045 on public.staff_operations_045(team_id,happened_on desc,id);
alter table public.staff_operations_045 enable row level security;
revoke all on public.staff_operations_045 from public,anon,authenticated;
grant select on public.staff_operations_045 to authenticated;
grant insert(team_id,kind,happened_on,subject,note,minutes,compensation_yen),
 update(voided) on public.staff_operations_045 to authenticated;

create function private.staff_operations_allowed_045(t uuid,k text) returns boolean
language sql stable security definer set search_path='' as $$
 select public.is_team_coach(t) and
 case coalesce((select team_kind from public.training_team_settings where team_id=t),'club')
  when 'club' then k='shift'
  when 'elementary_school' then k in ('handover','external')
  when 'middle_school' then k in ('handover','external')
  when 'high_school' then k in ('handover','external')
  else false
 end
$$;
revoke all on function private.staff_operations_allowed_045(uuid,text) from public,anon,authenticated;
grant execute on function private.staff_operations_allowed_045(uuid,text) to authenticated;
create policy manage_staff_operations_045 on public.staff_operations_045 for all to authenticated
 using(private.staff_operations_allowed_045(team_id,kind))
 with check(private.staff_operations_allowed_045(team_id,kind));
commit;
