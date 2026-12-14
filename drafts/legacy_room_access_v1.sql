-- Candidate only. Requires team_polls_052.sql and the existing legacy room RPC.
-- Covers all callers of can_access_chat, including private album object policies.
begin;
do $guard$
begin
  if to_regprocedure('public.can_access_chat(uuid,uuid)') is null
     or to_regprocedure('private.team_poll_access_052(uuid,uuid)') is null
     or has_function_privilege('anon','public.can_access_chat(uuid,uuid)','EXECUTE')
     or not has_function_privilege('authenticated','public.can_access_chat(uuid,uuid)','EXECUTE')
  then raise exception 'Unexpected legacy room access prerequisites'; end if;
end
$guard$;

create or replace function public.can_access_chat(p_team_id uuid,p_room_id uuid)
returns boolean language sql stable security definer set search_path='' as $$
 select public.is_team_member(p_team_id)
   and private.team_poll_access_052(p_team_id,auth.uid())
   and exists (
     select from public.chat_rooms r
     where r.team_id=p_team_id and r.id=p_room_id
       and (r.room_type='team' or exists (
         select from public.chat_room_members m
         where m.team_id=p_team_id and m.room_id=p_room_id and m.user_id=auth.uid()
       ))
   )
$$;
commit;
