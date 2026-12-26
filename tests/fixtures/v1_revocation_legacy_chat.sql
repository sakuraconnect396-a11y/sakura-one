-- Minimal, local-only model of the legacy chat/album/Storage access paths.

create table storage.objects(bucket_id text,name text);
create table chat_rooms(team_id uuid,id uuid,room_type text);
create table chat_room_members(team_id uuid,room_id uuid,user_id uuid);
create table chat_messages(team_id uuid,room_id uuid,sender_id uuid,id uuid,deleted_at timestamptz);
create table chat_message_reads(team_id uuid,room_id uuid,user_id uuid,message_id uuid);
create table team_albums(team_id uuid,id uuid,room_id uuid);
create table album_media(team_id uuid,album_id uuid,storage_path text);
-- Function loaded from the reviewed legacy definition.
revoke all on function can_access_chat from public;
grant execute on function can_access_chat to authenticated;
alter table chat_messages enable row level security;
alter table chat_message_reads enable row level security;
alter table team_albums enable row level security;
alter table album_media enable row level security;
alter table storage.objects enable row level security;
create policy chat_messages_read on chat_messages for select to authenticated
 using(can_access_chat(team_id,room_id) and deleted_at is null);
create policy chat_reads_select on chat_message_reads for select to authenticated
 using(can_access_chat(team_id,room_id) and exists(select from chat_messages m where
 m.team_id=chat_message_reads.team_id and m.room_id=chat_message_reads.room_id and m.id=message_id and m.deleted_at is null));
create view chat_unread_counts with(security_invoker=true) as
 select team_id,room_id,count(*) unread_count from chat_messages m where deleted_at is null and sender_id<>auth.uid()
 and not exists(select from chat_message_reads r where r.team_id=m.team_id and r.room_id=m.room_id and r.message_id=m.id and r.user_id=auth.uid())
 group by team_id,room_id;
create policy albums_member_read on team_albums for select to authenticated using(can_access_chat(team_id,room_id));
create policy album_media_member_read on album_media for select to authenticated using(
 exists(select from team_albums a where a.team_id=album_media.team_id and a.id=album_media.album_id and can_access_chat(a.team_id,a.room_id)));
create policy sakura_album_read on storage.objects for select to authenticated using(
 bucket_id='sakura-albums' and exists(select from album_media m join team_albums a
 on a.team_id=m.team_id and a.id=m.album_id where m.storage_path=objects.name and can_access_chat(a.team_id,a.room_id)));
grant usage on schema storage to authenticated;
grant select on chat_messages,chat_message_reads,chat_unread_counts,team_albums,album_media,storage.objects to authenticated;
insert into chat_rooms select team_id,gen_random_uuid(),kind from team_members
 cross join unnest(array['team','direct']) kind where role='parent';
insert into chat_room_members select m.team_id,r.id,m.user_id from team_members m join chat_rooms r using(team_id)
 where r.room_type='direct' and m.role in ('coach','parent');
insert into chat_messages select team_id,id,'10000000-0000-0000-0000-000000000001',gen_random_uuid(),null from chat_rooms;
insert into team_albums select team_id,gen_random_uuid(),id from chat_rooms;
insert into album_media select team_id,id,id::text from team_albums;
insert into storage.objects select 'sakura-albums',storage_path from album_media;
