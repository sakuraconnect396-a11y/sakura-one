-- Uses only the synthetic fixture in run_beta_chat_album_isolated.sh.
begin;
alter table public.chat_messages disable trigger legacy_room_messages_readonly_v1;
do $$ begin
 begin
  perform private.set_legacy_chat_readonly_v1('10000000-0000-4000-8000-000000000001',true);
  raise exception 'Switch was accepted without an active room message guard';
 exception when raise_exception then
  if sqlerrm not like 'Legacy chat guard missing or inactive:%' then raise; end if;
 end;
end $$;
alter table public.chat_messages enable trigger legacy_room_messages_readonly_v1;
select private.set_legacy_chat_readonly_v1('10000000-0000-4000-8000-000000000001',true);
set local role authenticated;
set local request.jwt.claim.sub='20000000-0000-4000-8000-000000000003';
do $$ declare archive jsonb; begin
 archive:=public.list_legacy_room_chat_v1('10000000-0000-4000-8000-000000000001','30000000-0000-4000-8000-000000000002');
 if archive->'read_only' is distinct from 'true'::jsonb
 or not exists(select from jsonb_array_elements(archive->'messages') m where m->>'body'='Synthetic private message')
 then raise exception 'The authorized legacy room archive was unavailable'; end if;
 if not exists(select from public.chat_messages where body='Synthetic private message')
 then raise exception 'Allowed legacy room history was lost'; end if;
 if not exists(select from public.team_albums where title='Synthetic private album')
 then raise exception 'Album history was lost'; end if;
 begin
  insert into public.chat_messages(team_id,room_id,body)
   values('10000000-0000-4000-8000-000000000001','30000000-0000-4000-8000-000000000002','Synthetic gated message');
  raise exception 'Legacy room send was accepted';
 exception when insufficient_privilege then
  if sqlerrm <> 'Legacy chat is read-only' then raise; end if;
 end;
end $$;
set local request.jwt.claim.sub='20000000-0000-4000-8000-000000000002';
do $$ begin
 begin
  perform public.list_legacy_room_chat_v1('10000000-0000-4000-8000-000000000001','30000000-0000-4000-8000-000000000002');
  raise exception 'Nonparticipant could read a room archive';
 exception when insufficient_privilege then null;
 end;
end $$;
reset role;
set local role anon;
do $$ begin
 begin
  perform public.list_legacy_room_chat_v1('10000000-0000-4000-8000-000000000001','30000000-0000-4000-8000-000000000001');
  raise exception 'Anonymous caller could read a room archive';
 exception when insufficient_privilege then null;
 end;
end $$;
reset role;
-- Trigger checks also run inside any existing SECURITY DEFINER room writer.
do $$ declare t uuid:='10000000-0000-4000-8000-000000000001'; begin
 begin
  insert into public.chat_rooms(team_id,name,room_type,created_by)
   values(t,'Synthetic new room','group','20000000-0000-4000-8000-000000000001');
  raise exception 'Room creation after switch was accepted';
 exception when insufficient_privilege then null;
 end;
 begin
  insert into public.chat_room_members(team_id,room_id,user_id)
   values(t,'30000000-0000-4000-8000-000000000002','20000000-0000-4000-8000-000000000002');
  raise exception 'New legacy room member after switch was accepted';
 exception when insufficient_privilege then null;
 end;
 begin
  update public.chat_messages set body='Synthetic disallowed edit' where team_id=t and body='Synthetic private message';
  raise exception 'Legacy room edit after switch was accepted';
 exception when insufficient_privilege then null;
 end;
 update public.chat_messages set deleted_at=clock_timestamp() where team_id=t and body='Synthetic private message';
 if not exists(select from public.chat_messages where team_id=t and body='Synthetic private message' and deleted_at is not null)
 then raise exception 'Legacy room moderation was blocked or deleted history'; end if;
 delete from public.chat_room_members where team_id=t and user_id='20000000-0000-4000-8000-000000000003';
end $$;
set local role authenticated;
set local request.jwt.claim.sub='20000000-0000-4000-8000-000000000003';
do $$ begin
 begin
  perform public.list_legacy_room_chat_v1('10000000-0000-4000-8000-000000000001','30000000-0000-4000-8000-000000000002');
  raise exception 'Removed room member could still read the archive';
 exception when insufficient_privilege then null;
 end;
end $$;
reset role;
select private.set_legacy_chat_readonly_v1('10000000-0000-4000-8000-000000000001',false);
set local role authenticated;
set local request.jwt.claim.sub='20000000-0000-4000-8000-000000000002';
insert into public.chat_messages(team_id,room_id,body)
 values('10000000-0000-4000-8000-000000000001','30000000-0000-4000-8000-000000000001','Synthetic send after rollback');
do $$ declare archive jsonb; begin
 archive:=public.list_legacy_room_chat_v1('10000000-0000-4000-8000-000000000001','30000000-0000-4000-8000-000000000001');
 if archive->'read_only' is distinct from 'false'::jsonb
 or not exists(select from jsonb_array_elements(archive->'messages') m where m->>'body'='Synthetic send after rollback')
 then raise exception 'Room archive did not reflect the rollback'; end if;
end $$;
rollback;
