-- Read access only; write RPCs and storage policies require separate review.
begin;
do $$ begin
 if current_database() <> 'upgraded_restore' or current_setting('sakura.isolated_beta_fixture',true) is distinct from 'true' then
 raise exception 'Isolated restore required'; end if;
end $$;
create function public.can_access_chat(p_team_id uuid,p_room_id uuid)
returns boolean language sql stable security definer set search_path='' as $$
 select auth.uid() is not null and public.is_team_member(p_team_id)
 and exists(select 1 from public.chat_rooms r where r.team_id=p_team_id and r.id=p_room_id
 and (r.room_type='team' or exists(select 1 from public.chat_room_members m
 where m.team_id=p_team_id and m.room_id=p_room_id and m.user_id=auth.uid())))
$$;
revoke all on function public.can_access_chat(uuid,uuid) from public,anon;
grant execute on function public.can_access_chat(uuid,uuid) to authenticated;
create policy chat_rooms_read on public.chat_rooms for select to authenticated using(public.can_access_chat(team_id,id));
create policy chat_members_read on public.chat_room_members for select to authenticated using(public.can_access_chat(team_id,room_id));
create policy chat_messages_read on public.chat_messages for select to authenticated using(public.can_access_chat(team_id,room_id) and deleted_at is null);
create policy albums_member_read on public.team_albums for select to authenticated using(public.can_access_chat(team_id,room_id));
create policy album_media_member_read on public.album_media for select to authenticated using(exists(
 select 1 from public.team_albums a where a.team_id=album_media.team_id and a.id=album_media.album_id
 and public.can_access_chat(a.team_id,a.room_id)));
grant select on public.chat_rooms,public.chat_room_members,public.chat_messages,public.team_albums,public.album_media to authenticated;
-- Apply legacy_room_access_v1.sql after its private access helper is available.
-- No write privileges, storage access, or live database changes in this stage.
commit;
