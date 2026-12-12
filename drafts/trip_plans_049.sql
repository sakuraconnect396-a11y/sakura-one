begin;
create table public.trip_plans_049 (
 team_id uuid not null,
 event_id uuid not null,
 meeting_time time,
 meeting_place text not null default '' check(length(meeting_place)<=160),
 transport text not null default '' check(length(transport)<=500),
 lodging text not null default '' check(length(lodging)<=300),
 packing text not null default '' check(length(packing)<=800),
 published boolean not null default false,
 primary key(team_id,event_id),
 foreign key(team_id,event_id) references public.team_events(team_id,id) on delete cascade,
 check(not published or length(btrim(meeting_place))>0)
);
alter table public.trip_plans_049 enable row level security;
revoke all on public.trip_plans_049 from public,anon,authenticated;
grant select,insert(team_id,event_id,meeting_time,meeting_place,transport,lodging,packing,published),
 update(meeting_time,meeting_place,transport,lodging,packing,published) on public.trip_plans_049 to authenticated;

create function private.trip_event_available_049(t uuid,e uuid,participant boolean) returns boolean
language sql stable security definer set search_path='' as $$
 select exists(select 1 from public.team_events v where v.team_id=t and v.id=e and not v.cancelled
  and v.event_type in ('competition','camp') and (
   (not participant and public.is_team_coach(t)) or (participant and exists(select 1 from public.event_attendance a
    where a.team_id=t and a.event_id=e and public.can_manage_attendance(t,a.athlete_id)))))
$$;
revoke all on function private.trip_event_available_049(uuid,uuid,boolean) from public,anon,authenticated;
grant execute on function private.trip_event_available_049(uuid,uuid,boolean) to authenticated;
create policy trip_plans_coach_049 on public.trip_plans_049 for all to authenticated
 using(public.is_team_coach(team_id))
 with check(public.is_team_coach(team_id) and private.trip_event_available_049(team_id,event_id,false));
create policy trip_plans_participant_049 on public.trip_plans_049 for select to authenticated
 using(published and private.trip_event_available_049(team_id,event_id,true));
commit;
