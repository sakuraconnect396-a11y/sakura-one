-- Candidate only: apply after 0.40 in an isolated restored database first.
-- A health assignment alone must not confer staff status.
begin;
do $guard$
begin
 if to_regclass('public.staff_permissions_040') is null
 or to_regclass('public.wellness_staff') is null
 or to_regprocedure('private.wellness_staff_allowed_039(uuid,uuid)') is null
 then raise exception 'Missing health access prerequisites'; end if;
end
$guard$;

-- Keep existing role restrictions and require a current coach membership
-- or an explicit staff registration in the same team.
create or replace function private.wellness_staff_allowed_039(t uuid,u uuid)
returns boolean language sql stable security definer set search_path='' as $$
 select t is not null and u is not null and (
   exists(select 1 from public.team_members m
     where m.team_id=t and m.user_id=u and m.role='coach')
   or (
     exists(select 1 from public.staff_permissions_040 s
       where s.team_id=t and s.user_id=u)
     and not exists(select 1 from public.team_members m
       where m.user_id=u and m.role in ('athlete','parent'))
   )
 )
$$;
-- Existing assignment, field consent and active athlete checks remain in
-- wellness_shared_039. Existing grants and ownership are preserved.
-- Review staff registration UI: registration must precede assignment.
commit;
