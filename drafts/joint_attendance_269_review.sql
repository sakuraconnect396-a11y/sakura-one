-- Review ONLY for tests/joint_fixture_269.sql. Never apply to a running service.
begin;
do $$begin
 if current_setting('sakura.isolated_joint_test',true) is distinct from 'yes'
 or not exists(select from pg_trigger where tgrelid='public.team_events'::regclass
 and tgname='practice_roster_v1' and tgfoid='public.practice_roster_v1()'::regprocedure)
 then raise exception 'isolated fixture required';end if;
end$$;
alter table public.team_events add joint_v1 boolean not null default false;
create table sakura_private.joint_targets269(
 team_id uuid,event_id uuid,athlete_id uuid, primary key(team_id,event_id,athlete_id),
 foreign key(team_id,event_id) references public.team_events(team_id,id),
 foreign key(team_id,athlete_id) references public.athletes(team_id,id));
revoke all on sakura_private.joint_targets269 from public,anon,authenticated;
alter table sakura_private.joint_targets269 enable row level security;

create function sakura_private.joint_actor269() returns uuid language sql stable security definer set search_path='' as $$
 select s.user_id from auth.sessions s where s.user_id=auth.uid() and s.id::text=auth.jwt()->>'session_id'
 and coalesce(auth.jwt()->>'is_anonymous','false')='false' and (s.not_after is null or s.not_after>now())
$$;
create function sakura_private.joint_access269(t uuid,e uuid,a uuid) returns boolean
language sql stable security definer set search_path='' as $$
 select not exists(select from public.team_events v where v.team_id=t and v.id=e and v.joint_v1)
 or exists(select from public.team_members m where m.team_id=t and m.user_id=sakura_private.joint_actor269() and
 (m.role='coach' or exists(
  select from sakura_private.joint_targets269 j join public.athletes x on x.team_id=t and x.id=j.athlete_id and x.status='active'
  where j.team_id=t and j.event_id=e and (a is null or a=j.athlete_id) and
  ((m.role='athlete' and x.user_id=m.user_id) or (m.role='parent' and exists(
   select from public.parent_links l where l.team_id=t and l.parent_user_id=m.user_id and l.athlete_id=x.id))))))
$$;
revoke all on function sakura_private.joint_actor269(),sakura_private.joint_access269(uuid,uuid,uuid) from public,anon,authenticated;
grant execute on function sakura_private.joint_access269(uuid,uuid,uuid) to authenticated;
create policy joint_event269 on public.team_events as restrictive for select to authenticated
 using(not joint_v1 or sakura_private.joint_access269(team_id,id,null));
create policy joint_insert269 on public.team_events as restrictive for insert to authenticated with check(not joint_v1);
create policy joint_edit269 on public.team_events as restrictive for update to authenticated
 using(not joint_v1 or (public.is_team_coach(team_id) and sakura_private.joint_access269(team_id,id,null)));
create policy joint_att269 on public.event_attendance as restrictive for all to authenticated
 using(sakura_private.joint_access269(team_id,event_id,athlete_id))
 with check(sakura_private.joint_access269(team_id,event_id,athlete_id));
create policy joint_makeup269 on public.makeup_requests as restrictive for select to authenticated
 using(sakura_private.joint_access269(team_id,source_event_id,athlete_id)
 and sakura_private.joint_access269(team_id,target_event_id,athlete_id));

-- PostgREST computed field. Never expose another family's IDs.
create function public.joint_ids_v1(public.team_events) returns uuid[] language sql stable security definer set search_path='' as $$
 select case when v.joint_v1 then array(select j.athlete_id from sakura_private.joint_targets269 j
  where j.team_id=v.team_id and j.event_id=v.id and sakura_private.joint_access269(v.team_id,v.id,j.athlete_id)) end
 from public.team_events v where v.team_id=$1.team_id and v.id=$1.id
$$;
create or replace trigger practice_roster_v1 after insert or update of event_type,calendar_location_id,attendance_required
 on public.team_events for each row when (not new.joint_v1) execute function public.practice_roster_v1();
create function sakura_private.joint_guard269() returns trigger language plpgsql security definer set search_path='' as $$
begin
 if tg_table_name='team_events' then
  if old.joint_v1<>new.joint_v1 or (old.joint_v1 and (new.event_type is distinct from 'practice' or new.calendar_location_id is not null
    or new.title is distinct from old.title or new.event_date is distinct from old.event_date or new.end_date is distinct from old.end_date or new.attendance_required is not true or (old.team_id,old.id) is distinct from (new.team_id,new.id))) then raise exception 'scope immutable';end if;
 elsif exists(select from public.team_events v where v.team_id=new.team_id and v.id=new.event_id and v.joint_v1)
 and not exists(select from sakura_private.joint_targets269 j where j.team_id=new.team_id and j.event_id=new.event_id and j.athlete_id=new.athlete_id)
 then raise exception 'outside joint roster' using errcode='42501';end if;
 return new;
end$$;
create trigger joint_scope269 before update on public.team_events for each row execute function sakura_private.joint_guard269();
create trigger joint_roster269 before insert or update on public.event_attendance for each row execute function sakura_private.joint_guard269();
create function sakura_private.joint_makeup_guard269() returns trigger language plpgsql security definer set search_path='' as $$
begin
 if exists(select from public.team_events where team_id=new.team_id and id=new.target_event_id and joint_v1)
 or not sakura_private.joint_access269(new.team_id,new.source_event_id,new.athlete_id)
 then raise exception 'not eligible' using errcode='42501';end if;
 return new;
end$$;
create trigger joint_request269 before insert on public.makeup_requests for each row execute function sakura_private.joint_makeup_guard269();

create function public.create_joint_v1(p_team uuid,p_ids uuid[],p_dates date[],p_event jsonb)
returns jsonb language plpgsql security definer set search_path='' as $$
declare u uuid:=sakura_private.joint_actor269();d date;eid uuid;first_day date:=p_dates[1];
 st time:=(p_event->>'start_time')::time;en time:=(p_event->>'end_time')::time;res jsonb:='[]';
begin
 perform from public.team_members where team_id=p_team and user_id=u and role='coach' for share;
 if not found then raise exception 'coach required' using errcode='42501';end if;
 if coalesce(cardinality(p_ids),0)<1 or coalesce(cardinality(p_dates),0) not between 1 and 53
 or cardinality(p_ids)*cardinality(p_dates)>1000 or cardinality(p_ids)<>(select count(distinct i) from unnest(p_ids)i)
 or first_day is null or first_day<(now() at time zone 'Asia/Tokyo')::date
 or exists(select from unnest(p_dates) with ordinality as k(x,n) where x is distinct from first_day+7*(n::int-1))
 or not coalesce(p_event->>'title' ~ '^合同練習($| ／ )',false) or length(p_event->>'title')>120
 or length(p_event->>'location')>160 or length(p_event->>'notes')>2000 or en<st
 then raise exception 'invalid joint practice' using errcode='22023';end if;
 perform from public.athletes where team_id=p_team and id=any(p_ids) and status='active' order by id for share;
 if (select count(*) from public.athletes where team_id=p_team and id=any(p_ids) and status='active')<>cardinality(p_ids)
 then raise exception 'invalid roster' using errcode='42501';end if;
 foreach d in array p_dates loop
  perform pg_advisory_xact_lock(hashtextextended(p_team::text||d::text,269));
  if exists(select from public.team_events v join sakura_private.joint_targets269 j on j.team_id=v.team_id and j.event_id=v.id
    where v.team_id=p_team and v.event_date=d and v.title=p_event->>'title' and v.start_time is not distinct from st
    and not v.cancelled and j.athlete_id=any(p_ids)) then raise exception 'duplicate practice' using errcode='23505';end if;
  eid:=gen_random_uuid();
  insert into public.team_events(team_id,id,event_type,title,event_date,end_date,start_time,end_time,location,notes,cancelled,attendance_required,joint_v1)
   values(p_team,eid,'practice',p_event->>'title',d,d,st,en,p_event->>'location',p_event->>'notes',false,true,true);
  insert into sakura_private.joint_targets269 select p_team,eid,a from unnest(p_ids)a;
  insert into public.event_attendance(team_id,event_id,athlete_id,status,updated_by)
   select p_team,eid,a,'attending',u from unnest(p_ids)a;
  res:=res||jsonb_build_object('id',eid,'team_id',p_team,'event_date',d,'athlete_ids',p_ids);
 end loop;
 return res;
end$$;
revoke all on function public.create_joint_v1(uuid,uuid[],date[],jsonb),public.joint_ids_v1(public.team_events),
 sakura_private.joint_guard269(),sakura_private.joint_makeup_guard269() from public,anon,authenticated;
grant execute on function public.create_joint_v1(uuid,uuid[],date[],jsonb),public.joint_ids_v1(public.team_events) to authenticated;
commit;
