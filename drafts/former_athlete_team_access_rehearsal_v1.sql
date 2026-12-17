-- Local rehearsal only. Do not install in staging/live or change the membership rows.
begin;

-- Keep the existing API, owner and grants. Policies that depend on this
-- predicate now use the current roster/link instead of trusting a stale role.
-- Paused members keep existing team reads; narrower feature rules still apply.
create or replace function public.is_team_member(tid uuid)
returns boolean language sql stable security definer set search_path='' as $$
 select exists (
  select 1 from public.team_members m
  where m.team_id=tid and m.user_id=auth.uid()
    and case m.role
     when 'coach' then true
     when 'athlete' then exists (
      select 1 from public.athletes a where a.team_id=m.team_id
       and a.user_id=m.user_id and a.status in ('active','paused'))
     when 'parent' then exists (
      select 1 from public.parent_links p join public.athletes a
       on a.team_id=p.team_id and a.id=p.athlete_id
      where p.team_id=m.team_id and p.parent_user_id=m.user_id
       and a.status in ('active','paused'))
     else false
    end
 );
$$;

commit;
