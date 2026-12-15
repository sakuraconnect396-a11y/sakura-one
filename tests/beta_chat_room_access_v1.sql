-- Run on isolated restore after chat read migration.
-- Supply synthetic fixture UUIDs via psql variables: team, other_team,
-- team_room, group_room, member_user, outsider_user, group_user.
\set ON_ERROR_STOP on
begin;
do $$ begin
 if current_database() <> 'upgraded_restore' or current_setting('sakura.isolated_beta_fixture',true) is distinct from 'true' then raise exception 'Isolated restore required'; end if;
end $$;
select set_config('test.team', :'team', true),set_config('test.other_team', :'other_team', true),
 set_config('test.team_room', :'team_room', true),set_config('test.group_room', :'group_room', true),
 set_config('test.member', :'member_user', true),set_config('test.outsider', :'outsider_user', true),
 set_config('test.group_user', :'group_user', true);
set local role authenticated;
select set_config('request.jwt.claim.sub',current_setting('test.member'),true);
do $$ begin
 if public.can_access_chat(current_setting('test.team')::uuid,current_setting('test.team_room')::uuid) is distinct from true then raise exception 'Team member denied'; end if;
 if public.can_access_chat(current_setting('test.team')::uuid,current_setting('test.group_room')::uuid) is distinct from false then raise exception 'Private room leaked'; end if;
 if public.can_access_chat(current_setting('test.other_team')::uuid,current_setting('test.team_room')::uuid) is distinct from false then raise exception 'Cross-team room leaked'; end if;
 if exists(select 1 from public.chat_rooms where id=current_setting('test.group_room')::uuid) then raise exception 'Private room RLS leaked'; end if;
 if exists(select 1 from public.chat_messages where room_id=current_setting('test.group_room')::uuid) then raise exception 'Private messages leaked'; end if;
 if exists(select 1 from public.team_albums where room_id=current_setting('test.group_room')::uuid) then raise exception 'Private albums leaked'; end if;
end $$;
select set_config('request.jwt.claim.sub',current_setting('test.outsider'),true);
do $$ begin
 if public.can_access_chat(current_setting('test.team')::uuid,current_setting('test.team_room')::uuid) is distinct from false then raise exception 'Outsider admitted'; end if;
 if exists(select 1 from public.chat_rooms where team_id=current_setting('test.team')::uuid) then raise exception 'Outsider room RLS leaked'; end if;
end $$;
select set_config('request.jwt.claim.sub',current_setting('test.group_user'),true);
do $$ begin
 if public.can_access_chat(current_setting('test.team')::uuid,current_setting('test.group_room')::uuid) is distinct from true then raise exception 'Group participant denied'; end if;
 if not exists(select 1 from public.chat_rooms where id=current_setting('test.group_room')::uuid) then raise exception 'Group participant RLS denied'; end if;
end $$;
rollback;
\echo PASS: room access behavior assertions
