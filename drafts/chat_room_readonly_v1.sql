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
commit;
