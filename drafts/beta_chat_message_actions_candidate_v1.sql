-- Beta follow-up candidate; apply only after base chat schema and backup verification.
begin;
do $$ begin
 if current_setting('sakura.beta_project_ref',true) is distinct from 'ueyiqauadzsghsvwchhj' then raise exception 'Explicit beta project selection required'; end if;
end $$;
-- Restrictive policy also applies when an existing permissive SELECT policy allows the room.
create policy chat_messages_hide_deleted_v1 on public.chat_messages
 as restrictive for select to authenticated using (deleted_at is null);
create table public.chat_message_reads(
 team_id uuid not null, room_id uuid not null, message_id uuid not null,
 user_id uuid not null default auth.uid() references auth.users(id),
 read_at timestamptz not null default now(),
 primary key(team_id,room_id,message_id,user_id),
 foreign key(team_id,room_id,message_id) references public.chat_messages(team_id,room_id,id) on delete cascade
);
alter table public.chat_message_reads enable row level security;
revoke all on public.chat_message_reads from public,anon,authenticated;
grant select on public.chat_message_reads to authenticated;
create policy chat_reads_self on public.chat_message_reads for select to authenticated
 using(user_id=auth.uid() and public.can_access_chat(team_id,room_id)
 and exists(select 1 from public.chat_messages m where m.team_id=chat_message_reads.team_id and m.room_id=chat_message_reads.room_id and m.id=chat_message_reads.message_id and m.deleted_at is null));
-- No direct UPDATE grant: immutable sender, room and timestamps remain server-controlled.
create function public.edit_chat_message_v1(p_team_id uuid,p_room_id uuid,p_message_id uuid,p_body text)
returns boolean language plpgsql security definer set search_path='' as $$
begin
 if auth.uid() is null or not public.can_access_chat(p_team_id,p_room_id) then return false; end if;
 if p_body is null or length(btrim(p_body)) not between 1 and 10000 then raise exception 'Invalid message'; end if;
 update public.chat_messages m set body=p_body,edited_at=now()
 where m.team_id=p_team_id and m.room_id=p_room_id and m.id=p_message_id
 and m.sender_id=auth.uid() and m.deleted_at is null
 and exists(select 1 from public.chat_rooms r join public.teams t on t.id=r.team_id
 where r.team_id=m.team_id and r.id=m.room_id and not r.archived and (r.room_type<>'direct' or t.direct_chat_enabled))
 and public.can_access_chat(m.team_id,m.room_id);
 return found;
end $$;
create function public.delete_chat_message_v1(p_team_id uuid,p_room_id uuid,p_message_id uuid)
returns boolean language plpgsql security definer set search_path='' as $$
begin
 if auth.uid() is null or not public.can_access_chat(p_team_id,p_room_id) then return false; end if;
 update public.chat_messages m set deleted_at=now()
 where m.team_id=p_team_id and m.room_id=p_room_id and m.id=p_message_id
 and m.sender_id=auth.uid() and m.deleted_at is null
 and public.can_access_chat(m.team_id,m.room_id);
 return found;
end $$;
create function public.mark_chat_read_v1(p_team_id uuid,p_room_id uuid,p_message_id uuid)
returns boolean language plpgsql security definer set search_path='' as $$
begin
 if auth.uid() is null or not public.can_access_chat(p_team_id,p_room_id) then return false; end if;
 insert into public.chat_message_reads(team_id,room_id,message_id,user_id)
 select m.team_id,m.room_id,m.id,auth.uid() from public.chat_messages m
 where m.team_id=p_team_id and m.room_id=p_room_id and m.id=p_message_id and m.deleted_at is null
 and public.can_access_chat(m.team_id,m.room_id)
 on conflict do nothing;
 return found or exists(select 1 from public.chat_message_reads r join public.chat_messages m on m.team_id=r.team_id and m.room_id=r.room_id and m.id=r.message_id where r.team_id=p_team_id and r.room_id=p_room_id and r.message_id=p_message_id and r.user_id=auth.uid() and m.deleted_at is null and public.can_access_chat(m.team_id,m.room_id));
end $$;
revoke all on function public.edit_chat_message_v1(uuid,uuid,uuid,text),public.delete_chat_message_v1(uuid,uuid,uuid),public.mark_chat_read_v1(uuid,uuid,uuid) from public,anon;
grant execute on function public.edit_chat_message_v1(uuid,uuid,uuid,text),public.delete_chat_message_v1(uuid,uuid,uuid),public.mark_chat_read_v1(uuid,uuid,uuid) to authenticated;
commit;
