-- A separate, non-API schema avoids recursive RLS between athletes and parent_links.
create schema sakura_link_v1;
revoke all on schema sakura_link_v1 from public,anon,authenticated;
create function sakura_link_v1.linked(t uuid,a uuid) returns boolean
 language sql stable security definer set search_path='' as $$
 select exists (
   select from public.team_members m join public.parent_links p
    on p.team_id=m.team_id and p.parent_user_id=m.user_id
   join public.athletes x on x.team_id=p.team_id and x.id=p.athlete_id
   where m.team_id=t and m.user_id=auth.uid() and m.role='parent'
     and p.athlete_id=a and x.status in ('active','paused'));
$$;
-- Recheck write authority after waiting for concurrent revocation. A plain stable
-- RLS predicate alone can observe the statement's pre-wait snapshot.
create function sakura_link_v1.lock_attendance(t uuid,a uuid) returns boolean
 language plpgsql volatile security definer set search_path='' as $$
declare actor uuid:=auth.uid(); member_role text; owner_id uuid;
begin
 select m.role into member_role from public.team_members m
 where m.team_id=t and m.user_id=actor for share;
 if not found then return false; end if;
 if member_role='coach' then return true; end if;
 select x.user_id into owner_id from public.athletes x
 where x.team_id=t and x.id=a and x.status='active' for share;
 if not found then return false; end if;
 if owner_id=actor then return true; end if;
 if member_role<>'parent' then return false; end if;
 perform from public.parent_links p where p.team_id=t and p.athlete_id=a
   and p.parent_user_id=actor for share;
 return found;
end $$;
revoke all on all functions in schema sakura_link_v1 from public,anon,authenticated;
grant usage on schema sakura_link_v1 to authenticated;
grant execute on all functions in schema sakura_link_v1 to authenticated;
create policy v1_live_child on public.parent_links as restrictive for select to authenticated
 using (public.is_team_coach(team_id) or
  (parent_user_id=auth.uid() and sakura_link_v1.linked(team_id,athlete_id)));
create policy v1_attendance_write on public.event_attendance as restrictive for update to authenticated
 using (true) with check (sakura_link_v1.lock_attendance(team_id,athlete_id));
