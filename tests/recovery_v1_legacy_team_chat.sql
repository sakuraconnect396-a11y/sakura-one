-- Exercise the staged switch only in the disposable restored database.
begin;
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000002';
select public.team_messages_write_052('00000000-0000-0000-0000-000000000001','89000000-0000-0000-0000-000000000011','send','架空の切替前投稿','架空',null);
do $$ begin
 begin
  perform private.set_legacy_chat_readonly_v1('00000000-0000-0000-0000-000000000001',true);
  raise exception 'Client could switch legacy chat';
 exception when insufficient_privilege then null;
 end;
end $$;
reset role;
select private.set_legacy_chat_readonly_v1('00000000-0000-0000-0000-000000000001',true);
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000002';
do $$ declare t uuid:='00000000-0000-0000-0000-000000000001'; begin
 if not exists(select from jsonb_array_elements(public.team_messages_list_052(t)) m where m->>'body'='架空の切替前投稿')
 then raise exception 'Legacy history lost during switch'; end if;
 begin
  perform public.team_messages_write_052(t,'89000000-0000-0000-0000-000000000012','send','架空の切替後投稿','架空',null);
  raise exception 'Legacy shared send was accepted';
 exception when insufficient_privilege then
  if sqlerrm <> 'Legacy chat is read-only' then raise; end if;
 end;
 begin
  perform public.team_messages_write_052(t,'89000000-0000-0000-0000-000000000011','edit','架空の編集',null,1);
  raise exception 'Legacy edit was accepted';
 exception when insufficient_privilege then
  if sqlerrm <> 'Legacy chat is read-only' then raise; end if;
 end;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
do $$ declare t uuid:='00000000-0000-0000-0000-000000000001'; begin
 if public.team_messages_write_052(t,'89000000-0000-0000-0000-000000000011','archive',null,null,1) is distinct from true
 then raise exception 'Existing moderation is unavailable'; end if;
 if public.send_chat_dispatch_v1(t,'89000000-0000-0000-0000-000000000013','broadcast',null,'架空の新しい連絡',
   public.preview_chat_dispatch_v1(t,'broadcast',null)->>'stamp') is distinct from true
 then raise exception 'Scoped chat blocked by legacy switch'; end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000005';
do $$ begin
 if public.team_messages_write_052('00000000-0000-0000-0000-000000000002',
  '89000000-0000-0000-0000-000000000014','send','架空の別チーム投稿','架空',null) is distinct from true
 then raise exception 'Unswitched team chat was blocked'; end if;
end $$;
reset role;
select private.set_legacy_chat_readonly_v1('00000000-0000-0000-0000-000000000001',false);
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000002';
do $$ begin
 if public.team_messages_write_052('00000000-0000-0000-0000-000000000001',
  '89000000-0000-0000-0000-000000000012','send','架空の切替取消後投稿','架空',null) is distinct from true
 then raise exception 'Legacy rollback did not restore availability'; end if;
end $$;
rollback;
