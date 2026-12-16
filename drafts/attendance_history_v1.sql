-- Post-0.40 release candidate. Existing attendance and legacy notifications stay unchanged.
begin;
create table private.attendance_history_v1(
 id bigint generated always as identity primary key,
 team_id uuid not null,
 event_id uuid not null,
 athlete_id uuid not null,
 changed_at timestamptz not null default clock_timestamp(),
 actor_id uuid,
 actor_role text not null check(actor_role in ('athlete','parent','coach','system','unknown')),
 previous_status text not null,
 status text not null,
 reason text
);
alter table private.attendance_history_v1 enable row level security;
revoke all on private.attendance_history_v1 from public,anon,authenticated;
revoke all on sequence private.attendance_history_v1_id_seq from public,anon,authenticated;
create index attendance_history_v1_lookup on private.attendance_history_v1(team_id,event_id,athlete_id,id desc);

create function private.log_attendance_history_v1() returns trigger
language plpgsql security definer set search_path='' as $$
declare actor uuid:=auth.uid(); kind text;
begin
 -- Target registration is not an answer; only record changes to an existing answer.
 if (old.status,old.reason) is not distinct from (new.status,new.reason) then return new; end if;
 kind:=case
  when actor is null then 'system'
  when public.is_team_coach(new.team_id) then 'coach'
  when exists(select 1 from public.athletes a where a.team_id=new.team_id and a.id=new.athlete_id and a.user_id=actor) then 'athlete'
  when exists(select 1 from public.parent_links l where l.team_id=new.team_id and l.athlete_id=new.athlete_id and l.parent_user_id=actor) then 'parent'
  else 'unknown' end;
 insert into private.attendance_history_v1(team_id,event_id,athlete_id,actor_id,actor_role,previous_status,status,reason)
 values(new.team_id,new.event_id,new.athlete_id,actor,kind,old.status,new.status,new.reason);
 return new;
end $$;
revoke all on function private.log_attendance_history_v1() from public,anon,authenticated;
create trigger attendance_history_v1 after update of status,reason on public.event_attendance
for each row execute function private.log_attendance_history_v1();

create function public.read_attendance_history_v1(p_team uuid,p_event uuid,p_athlete uuid,p_before bigint default null)
returns table(id text,changed_at timestamptz,actor_role text,actor_ref text,previous_status text,status text,reason text)
language plpgsql stable security definer set search_path='' as $$
begin
 if auth.uid() is null or not coalesce(public.is_team_coach(p_team),false)
 then raise exception 'Coach access required' using errcode='42501'; end if;
 if not exists(select 1 from public.team_events e where e.team_id=p_team and e.id=p_event)
 then return; end if;
 return query select h.id::text,h.changed_at,h.actor_role,
  case when h.actor_id=auth.uid() then 'self'
       when h.actor_id is not null and h.actor_role in ('coach','parent')
       then upper(left(encode(sha256(convert_to(p_team::text||':'||h.actor_id::text,'UTF8')),'hex'),10))
       else null end,
  h.previous_status,h.status,h.reason
 from private.attendance_history_v1 h
 where h.team_id=p_team and h.event_id=p_event and h.athlete_id=p_athlete
 and (p_before is null or h.id<p_before)
 order by h.id desc limit 21;
end $$;
revoke all on function public.read_attendance_history_v1(uuid,uuid,uuid,bigint) from public,anon,authenticated;
grant execute on function public.read_attendance_history_v1(uuid,uuid,uuid,bigint) to authenticated;
commit;
