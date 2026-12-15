-- Isolated rehearsal only. Storage upload/delete policies and media RPCs follow separately.
begin;
do $$ begin
 if current_database() <> 'upgraded_restore' or current_setting('sakura.isolated_beta_fixture',true) is distinct from 'true' then
 raise exception 'Isolated restore required'; end if;
end $$;
alter table public.teams add column if not exists album_member_upload_enabled boolean not null default false;
alter table public.teams add column if not exists direct_chat_enabled boolean not null default false;
create function public.can_upload_album_media(p_team_id uuid,p_album_id uuid)
returns boolean language sql stable security definer set search_path='' as $$
 select exists(select 1 from public.team_albums a join public.teams t on t.id=a.team_id
 join public.chat_rooms r on r.team_id=a.team_id and r.id=a.room_id
 where a.team_id=p_team_id and a.id=p_album_id and auth.uid() is not null
 and public.can_access_chat(a.team_id,a.room_id) and not r.archived and r.room_type<>'direct'
 and (public.is_team_coach(a.team_id) or t.album_member_upload_enabled))
$$;
create function public.can_delete_album_media(p_storage_path text)
returns boolean language sql stable security definer set search_path='' as $$
 select exists(select 1 from public.album_media m join public.team_albums a on a.team_id=m.team_id and a.id=m.album_id
 where m.storage_path=p_storage_path and auth.uid() is not null and public.can_access_chat(a.team_id,a.room_id)
 and (m.uploaded_by=auth.uid() or public.is_team_coach(m.team_id)))
$$;
revoke all on function public.can_upload_album_media(uuid,uuid),public.can_delete_album_media(text) from public,anon;
grant execute on function public.can_upload_album_media(uuid,uuid),public.can_delete_album_media(text) to authenticated;
create policy chat_messages_send on public.chat_messages for insert to authenticated with check(
 sender_id=auth.uid() and public.can_access_chat(team_id,room_id)
 and exists(select 1 from public.chat_rooms r join public.teams t on t.id=r.team_id
 where r.team_id=chat_messages.team_id and r.id=chat_messages.room_id and not r.archived
 and (r.room_type<>'direct' or t.direct_chat_enabled)));
grant insert(team_id,room_id,body) on public.chat_messages to authenticated;
create policy albums_coach_insert on public.team_albums for insert to authenticated with check(
 public.is_team_coach(team_id) and created_by=auth.uid() and public.can_access_chat(team_id,room_id)
 and exists(select 1 from public.chat_rooms r where r.team_id=team_albums.team_id and r.id=team_albums.room_id
 and not r.archived and r.room_type<>'direct'));
create policy albums_coach_update on public.team_albums for update to authenticated
 using(public.is_team_coach(team_id) and public.can_access_chat(team_id,room_id))
 with check(public.is_team_coach(team_id) and public.can_access_chat(team_id,room_id));
grant insert(team_id,room_id,title,description,event_date),update(title,description,event_date) on public.team_albums to authenticated;
-- Do not grant direct media writes or deletes: object and metadata consistency must be tested first.
commit;
