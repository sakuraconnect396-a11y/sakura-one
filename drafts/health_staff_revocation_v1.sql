-- Candidate only; preserve registration eligibility helper.
begin;
do $$ begin
 if current_database() <> 'upgraded_restore' or current_setting('sakura.isolated_beta_fixture',true) is distinct from 'true' then raise exception 'Isolated restore required'; end if;
 if to_regprocedure('private.wellness_shared_039(uuid,uuid,text)') is null then raise exception 'Missing health sharing function'; end if;
end $$;
create or replace function private.wellness_staff_current_v1(t uuid,u uuid)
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

revoke all on function private.wellness_staff_current_v1(uuid,uuid) from public,anon,authenticated;
-- Preserve the existing sharing function and replace only its staff eligibility predicate.
do $$
declare original text; revised text;
begin
 original := pg_get_functiondef('private.wellness_shared_039(uuid,uuid,text)'::regprocedure);
 revised := replace(original,'private.wellness_staff_allowed_039(t,auth.uid())','private.wellness_staff_current_v1(t,auth.uid())');
 if revised=original or (length(original)-length(replace(original,'private.wellness_staff_allowed_039(t,auth.uid())','')))/length('private.wellness_staff_allowed_039(t,auth.uid())') <> 1 then raise exception 'Unexpected sharing function; review manually'; end if;
 execute revised;
end $$;
commit;
