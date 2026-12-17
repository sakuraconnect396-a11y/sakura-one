-- Only for projects with the legacy room schema. Install after the state migration.
-- Chat reads, album reads/writes, and participant removal are not changed.
begin;
do $$ begin
 if num_nonnulls(to_regclass('public.chat_rooms'),to_regclass('public.chat_room_members'),to_regclass('public.chat_messages'))<>3
 then raise exception 'Verified room chat schema required'; end if;
end $$;
create function private.guard_legacy_room_chat_v1() returns trigger
language plpgsql security definer set search_path='' as $$
begin
 if tg_op='UPDATE' then
  if tg_table_name='chat_rooms' and (to_jsonb(old)->>'archived')='false' and (to_jsonb(new)->>'archived')='true'
   and (to_jsonb(old)-'archived')=(to_jsonb(new)-'archived')
  then return new; end if;
  if tg_table_name='chat_messages' and (to_jsonb(old)->>'deleted_at') is null and (to_jsonb(new)->>'deleted_at') is not null
   and (to_jsonb(old)-'deleted_at')=(to_jsonb(new)-'deleted_at')
  then return new; end if;
 end if;
 if tg_op<>'INSERT' then perform private.assert_legacy_chat_writable_v1(old.team_id); end if;
 if tg_op<>'DELETE' then
  if tg_op='INSERT' or new.team_id is distinct from old.team_id then perform private.assert_legacy_chat_writable_v1(new.team_id); end if;
  return new;
 end if;
 return old;
end $$;
revoke all on function private.guard_legacy_room_chat_v1() from public,anon,authenticated;
create trigger legacy_room_readonly_v1 before insert or update or delete on public.chat_rooms
 for each row execute function private.guard_legacy_room_chat_v1();
create trigger legacy_room_members_readonly_v1 before insert or update on public.chat_room_members
 for each row execute function private.guard_legacy_room_chat_v1();
create trigger legacy_room_messages_readonly_v1 before insert or update or delete on public.chat_messages
 for each row execute function private.guard_legacy_room_chat_v1();
-- Only this helper reads the private flag. History stays subject to the
-- invoking member's existing chat_messages grants and row-level policies.
create function private.legacy_room_readonly_v1(t uuid,r uuid)
returns boolean language plpgsql stable security definer set search_path='' as $$
begin
 if public.can_access_chat(t,r) is distinct from true
 then raise exception 'Room access required' using errcode='42501'; end if;
 return exists(select 1 from private.legacy_chat_readonly_v1 x where x.team_id=t);
end $$;
create function public.list_legacy_room_chat_v1(p_team uuid,p_room uuid)
returns jsonb language plpgsql stable security invoker set search_path='' as $$
declare flag boolean:=private.legacy_room_readonly_v1(p_team,p_room); history jsonb;
begin
 select coalesce(jsonb_agg(to_jsonb(m) order by m.created_at,m.id),'[]'::jsonb)
 into history from (
  select x.id,x.sender_id,x.body,x.created_at from public.chat_messages x
  where (x.team_id,x.room_id)=(p_team,p_room) and x.deleted_at is null
  order by x.created_at desc,x.id desc limit 100
 ) m;
 return jsonb_build_object('read_only',flag,'messages',history);
end $$;
revoke all on function public.list_legacy_room_chat_v1(uuid,uuid),private.legacy_room_readonly_v1(uuid,uuid) from public,anon,authenticated;
grant execute on function public.list_legacy_room_chat_v1(uuid,uuid),private.legacy_room_readonly_v1(uuid,uuid) to authenticated;
commit;
