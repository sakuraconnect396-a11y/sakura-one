-- Isolated development only. Initial managers are explicitly provisioned by the DB administrator.
-- 0.40 staff permissions are editable by coaches and are not an authorization source here.
begin;
create table private.reflection_assignment_managers_052 (
 team_id uuid not null,
 user_id uuid not null,
 role text generated always as ('coach'::text) stored,
 primary key(team_id,user_id),
 foreign key(team_id,user_id,role) references public.team_members(team_id,user_id,role) on delete cascade
);
alter table private.reflection_assignment_managers_052 enable row level security;
revoke all on private.reflection_assignment_managers_052 from public,anon,authenticated;

create function private.reflection_assignment_manager_052(t uuid)
returns boolean language sql stable security invoker set search_path='' as $$
 select auth.uid() is not null and exists(select 1 from private.reflection_assignment_managers_052 m
 where m.team_id=t and m.user_id=auth.uid())
$$;

-- NULL means the panel is not available to this user. No reflection contents, emails, or health data.
create function public.reflection_assignment_roster_052(p_team uuid,p_athlete uuid,p_search text)
returns jsonb language plpgsql stable security definer set search_path='' as $$
declare result jsonb; term text:=left(btrim(coalesce(p_search,'')),80);
begin
 if not private.reflection_assignment_manager_052(p_team) then return null; end if;
 if p_athlete is null then
  with candidates as (
   select a.id,a.name from public.athletes a where a.team_id=p_team and a.status='active'
    and (term='' or strpos(lower(a.name),lower(term))>0)
   order by a.name,a.id limit 51
  ), numbered as (select *,row_number() over(order by name,id) as n from candidates)
  select jsonb_build_object('items',coalesce(jsonb_agg(jsonb_build_object('id',id,'name',name) order by n)
   filter(where n<=50),'[]'::jsonb),'more',count(*)>50) into result from numbered;
 else
  if not exists(select 1 from public.athletes a where a.team_id=p_team and a.id=p_athlete and a.status='active')
   then raise exception 'Athlete unavailable' using errcode='22023'; end if;
  with labels as (
   select m.user_id as id,
    coalesce(nullif(left(btrim(u.raw_user_meta_data->>'display_name'),60),''),'コーチ')||
     '（ID: '||right(m.user_id::text,8)||'）' as name,
    s.coach_id is not null as assigned
   from public.team_members m join auth.users u on u.id=m.user_id
   left join public.reflection_coach_assignments_052 s
    on s.team_id=m.team_id and s.athlete_id=p_athlete and s.coach_id=m.user_id
   where m.team_id=p_team and m.role='coach'
  ), candidates as (
   select * from labels where term='' or strpos(lower(name),lower(term))>0
   order by assigned desc,name,id limit 51
  ), numbered as (select *,row_number() over(order by assigned desc,name,id) as n from candidates)
  select jsonb_build_object('items',coalesce(jsonb_agg(jsonb_build_object('id',id,'name',name,'assigned',assigned)
   order by n) filter(where n<=50),'[]'::jsonb),'more',count(*)>50) into result from numbered;
 end if;
 return result;
end $$;

create function public.reflection_assignment_save_052(p_team uuid,p_athlete uuid,p_coach uuid,p_assigned boolean)
returns boolean language plpgsql security definer set search_path='' as $$
begin
 -- Hold the membership row before the capability row (also the order of the FK cascade).
 perform 1 from public.team_members m where m.team_id=p_team and m.user_id=auth.uid() and m.role='coach' for key share;
 if not found then raise exception 'Access denied' using errcode='42501'; end if;
 perform 1 from private.reflection_assignment_managers_052 m where m.team_id=p_team and m.user_id=auth.uid() for key share;
 if not found then raise exception 'Access denied' using errcode='42501'; end if;
 if p_assigned is null or p_athlete is null or p_coach is null then raise exception 'Invalid assignment' using errcode='22023'; end if;
 if p_assigned then
  perform 1 from public.athletes a where a.team_id=p_team and a.id=p_athlete and a.status='active' for share;
  if not found then raise exception 'Athlete unavailable' using errcode='22023'; end if;
  perform 1 from public.team_members m where m.team_id=p_team and m.user_id=p_coach and m.role='coach' for key share;
  if not found then raise exception 'Coach unavailable' using errcode='22023'; end if;
  insert into public.reflection_coach_assignments_052(team_id,athlete_id,coach_id)
   values(p_team,p_athlete,p_coach) on conflict do nothing;
 else
  delete from public.reflection_coach_assignments_052 where team_id=p_team and athlete_id=p_athlete and coach_id=p_coach;
 end if;
 return true;
end $$;

revoke all on function private.reflection_assignment_manager_052(uuid),
 public.reflection_assignment_roster_052(uuid,uuid,text),public.reflection_assignment_save_052(uuid,uuid,uuid,boolean)
 from public,anon,authenticated;
grant execute on function public.reflection_assignment_roster_052(uuid,uuid,text),
 public.reflection_assignment_save_052(uuid,uuid,uuid,boolean) to authenticated;
commit;
