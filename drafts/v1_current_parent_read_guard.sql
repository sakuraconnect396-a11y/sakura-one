-- Candidate for direct reads and the attendance helper. Does not change links or grant any access.
begin;
set local lock_timeout = '2s';
set local search_path = public, pg_catalog;
lock table public.parent_links in share row exclusive mode;
do $guard$
begin
 if not exists (
  select from pg_catalog.pg_policies p join pg_catalog.pg_tables t using(schemaname,tablename)
  where p.schemaname='public' and p.tablename='parent_links' and p.policyname='parent_link_read'
    and p.cmd='SELECT' and p.permissive='PERMISSIVE' and p.roles='{authenticated}'
    and p.qual='(is_team_member(team_id) AND ((parent_user_id = auth.uid()) OR is_team_coach(team_id)))'
    and t.rowsecurity
 ) or exists (
  select from pg_catalog.pg_policies where schemaname='public' and tablename='parent_links'
    and policyname='v1_current_parent_read_guard'
 ) then raise exception 'Unexpected link policy or guard already installed'; end if;
end $guard$;
create policy v1_current_parent_read_guard on public.parent_links as restrictive for select to authenticated
 using (public.is_team_coach(team_id) or (
   parent_user_id=auth.uid() and exists (
    select from public.team_members m where m.team_id=parent_links.team_id
      and m.user_id=auth.uid() and m.role='parent')));
-- The definer helper bypasses the link table's RLS. Preserve owner and ACL.
do $check$
begin
 if replace(pg_catalog.pg_get_functiondef(
   'public.can_manage_attendance(uuid,uuid)'::regprocedure), chr(13), '') <>
   $before$CREATE OR REPLACE FUNCTION public.can_manage_attendance(p_team_id uuid, p_athlete_id uuid)
 RETURNS boolean
 LANGUAGE sql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
  SELECT public.is_team_member(p_team_id)
  AND EXISTS (
    SELECT 1 FROM public.athletes a
    WHERE a.team_id = p_team_id
    AND a.id = p_athlete_id
    AND a.status = 'active'
    AND (
      a.user_id = auth.uid()
      OR EXISTS (
        SELECT 1 FROM public.parent_links p
        WHERE p.team_id = a.team_id
        AND p.athlete_id = a.id
        AND p.parent_user_id = auth.uid()
      )
    )
  );
$function$
$before$ then raise exception 'Unexpected attendance helper'; end if;
end $check$;
CREATE OR REPLACE FUNCTION public.can_manage_attendance(p_team_id uuid, p_athlete_id uuid)
 RETURNS boolean
 LANGUAGE sql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
  SELECT public.is_team_member(p_team_id)
  AND EXISTS (
    SELECT 1 FROM public.athletes a
    WHERE a.team_id = p_team_id
    AND a.id = p_athlete_id
    AND a.status = 'active'
    AND (
      a.user_id = auth.uid()
      OR EXISTS (
        SELECT 1 FROM public.parent_links p
        JOIN public.team_members m ON m.team_id=p.team_id AND m.user_id=p.parent_user_id
          AND m.role='parent'
        WHERE p.team_id = a.team_id
        AND p.athlete_id = a.id
        AND p.parent_user_id = auth.uid()
      )
    )
  );
$function$;
commit;
