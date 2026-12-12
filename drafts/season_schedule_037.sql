begin;

alter table public.team_events
 add column calendar_location_id uuid,
 add column calendar_closure boolean not null default false,
 add column calendar_discipline text,
 add column calendar_goal text,
 add foreign key (team_id,calendar_location_id) references public.team_locations(team_id,id),
 add check (not calendar_closure or (event_type='other' and not attendance_required)),
 add check (calendar_discipline is null or length(calendar_discipline)<=120),
 add check (calendar_goal is null or length(calendar_goal)<=120);
grant select(calendar_location_id,calendar_closure,calendar_discipline,calendar_goal),
 insert(calendar_location_id,calendar_closure,calendar_discipline,calendar_goal),
 update(calendar_location_id,calendar_closure,calendar_discipline,calendar_goal) on public.team_events to authenticated;

create table public.athlete_schedule_entries (
 id uuid primary key default gen_random_uuid(),
 team_id uuid not null,
 athlete_id uuid not null,
 title text not null check (length(btrim(title)) between 1 and 120),
 kind text not null check (kind in ('competition','school_club','school','exam','personal','camp','other')),
 start_date date not null,
 end_date date not null check (end_date>=start_date),
 start_time time,
 end_time time,
 location text check(length(location)<=160),
 notes text check(length(notes)<=2000),
 discipline text check(length(discipline)<=120),
 goal text check(length(goal)<=120),
 foreign key (team_id,athlete_id) references public.athletes(team_id,id) on delete cascade,
 check (start_date<>end_date or start_time is null or end_time is null or end_time>=start_time),
 check (kind='competition' or (discipline is null and goal is null))
);
create unique index athlete_schedule_unique on public.athlete_schedule_entries
 (team_id,athlete_id,kind,lower(btrim(title)),start_date,end_date,coalesce(start_time,time '24:00'),lower(btrim(coalesce(location,''))));
create index athlete_schedule_dates on public.athlete_schedule_entries(team_id,start_date,end_date);
alter table public.athlete_schedule_entries enable row level security;
revoke all on public.athlete_schedule_entries from public,anon,authenticated;
grant select,delete on public.athlete_schedule_entries to authenticated;
grant insert(team_id,athlete_id,title,kind,start_date,end_date,start_time,end_time,location,notes,discipline,goal),
 update(title,kind,start_date,end_date,start_time,end_time,location,notes,discipline,goal) on public.athlete_schedule_entries to authenticated;

create policy athlete_schedule_read on public.athlete_schedule_entries for select to authenticated using (
 public.is_team_coach(team_id) or public.can_manage_attendance(team_id,athlete_id)
);
create policy athlete_schedule_insert on public.athlete_schedule_entries for insert to authenticated with check (
 public.is_team_coach(team_id) or (
 public.is_team_member(team_id) and exists(select 1 from public.athletes a
 where a.team_id=athlete_schedule_entries.team_id and a.id=athlete_schedule_entries.athlete_id
 and a.user_id=auth.uid() and a.status='active')
 ));
create policy athlete_schedule_update on public.athlete_schedule_entries for update to authenticated using (
 public.is_team_coach(team_id) or (
 public.is_team_member(team_id) and exists(select 1 from public.athletes a
 where a.team_id=athlete_schedule_entries.team_id and a.id=athlete_schedule_entries.athlete_id
 and a.user_id=auth.uid() and a.status='active')
 ));
create policy athlete_schedule_delete on public.athlete_schedule_entries for delete to authenticated using (
 public.is_team_coach(team_id) or (
 public.is_team_member(team_id) and exists(select 1 from public.athletes a
 where a.team_id=athlete_schedule_entries.team_id and a.id=athlete_schedule_entries.athlete_id
 and a.user_id=auth.uid() and a.status='active')
 ));

create function private.notify_athlete_schedule_037() returns trigger language plpgsql security definer set search_path='' as $$
begin
 if tg_op='UPDATE' and new is not distinct from old then return new; end if;
 insert into public.notifications(team_id,user_id,notification_type,title,body,reference_id)
 select distinct old.team_id,m.user_id,'event',
 case when tg_op='DELETE' then '個人予定が取り消されました' else '個人予定が変更されました' end,
 '予定画面をご確認ください。',null::uuid
 from public.team_members m
 join public.athletes a on a.team_id=m.team_id and a.id=old.athlete_id and a.status='active'
 where m.team_id=old.team_id and m.user_id is distinct from auth.uid()
 and (m.role='coach' or m.user_id=a.user_id or exists(select 1 from public.parent_links p
 where p.team_id=a.team_id and p.athlete_id=a.id and p.parent_user_id=m.user_id));
 return null;
end $$;
revoke all on function private.notify_athlete_schedule_037() from public,anon,authenticated;
create trigger notify_athlete_schedule_037 after update or delete on public.athlete_schedule_entries
for each row execute function private.notify_athlete_schedule_037();

-- Detect new duplicates while retaining all pre-existing event rows and attendance keys.
create function private.prevent_duplicate_team_event_037() returns trigger language plpgsql set search_path='' as $$
begin
 if new.cancelled then return new; end if;
 if tg_op='UPDATE' and not old.cancelled and
  row(old.team_id,old.event_type,old.calendar_closure,old.title,old.event_date,old.end_date,old.start_time,old.location,old.calendar_location_id)
  is not distinct from
  row(new.team_id,new.event_type,new.calendar_closure,new.title,new.event_date,new.end_date,new.start_time,new.location,new.calendar_location_id)
 then return new; end if;
 perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(new.team_id::text,37));
 if exists(select 1 from public.team_events e where e.team_id=new.team_id and e.id<>new.id and not e.cancelled
  and e.event_type=new.event_type and e.calendar_closure=new.calendar_closure
  and lower(btrim(e.title))=lower(btrim(new.title)) and e.event_date=new.event_date
  and coalesce(e.end_date,e.event_date)=coalesce(new.end_date,new.event_date)
  and e.start_time is not distinct from new.start_time
  and (case when new.calendar_location_id is null or e.calendar_location_id is null
    then lower(btrim(coalesce(e.location,'')))=lower(btrim(coalesce(new.location,'')))
    else e.calendar_location_id=new.calendar_location_id end)
 ) then raise exception 'Duplicate team event' using errcode='23505'; end if;
 return new;
end $$;
revoke all on function private.prevent_duplicate_team_event_037() from public,anon,authenticated;
create trigger prevent_duplicate_team_event_037 before insert or update on public.team_events
for each row execute function private.prevent_duplicate_team_event_037();

commit;
