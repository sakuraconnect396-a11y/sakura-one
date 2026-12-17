-- Existing team-wide messages remain visible via their original role checks.
begin;
create function private.guard_legacy_team_chat_v1() returns trigger
language plpgsql security definer set search_path='' as $$
begin
 if tg_op='UPDATE' and old.archived is false and new.archived is true
  and new.revision=old.revision+1
  and (to_jsonb(old)-array['archived','revision'])=(to_jsonb(new)-array['archived','revision'])
 then return new; end if;
 if tg_op<>'INSERT' then perform private.assert_legacy_chat_writable_v1(old.team_id); end if;
 if tg_op<>'DELETE' then
  if tg_op='INSERT' or new.team_id is distinct from old.team_id then perform private.assert_legacy_chat_writable_v1(new.team_id); end if;
  return new;
 end if;
 return old;
end $$;
revoke all on function private.guard_legacy_team_chat_v1() from public,anon,authenticated;
create trigger legacy_team_readonly_v1 before insert or update or delete on private.team_messages_052
 for each row execute function private.guard_legacy_team_chat_v1();
-- Return flag and page in the same snapshot. Do not disclose the flag to
-- accounts that cannot read this team's legacy history.
create function public.list_legacy_team_chat_v1(p_team uuid,p_before timestamptz default null,p_cursor uuid default null)
returns jsonb language plpgsql stable security definer set search_path='' as $$
begin
 if not private.team_poll_access_052(p_team,auth.uid())
 then raise exception 'Membership required' using errcode='42501'; end if;
 return jsonb_build_object(
  'read_only',exists(select 1 from private.legacy_chat_readonly_v1 x where x.team_id=p_team),
  'messages',private.team_messages_list_052(p_team,p_before,p_cursor)
 );
end $$;
revoke all on function public.list_legacy_team_chat_v1(uuid,timestamptz,uuid) from public,anon,authenticated;
grant execute on function public.list_legacy_team_chat_v1(uuid,timestamptz,uuid) to authenticated;
commit;
