\set ON_ERROR_STOP on
begin;
do $$ begin
 if current_database()<>'upgraded_restore' or current_setting('sakura.isolated_beta_fixture',true) is distinct from 'true' then raise exception 'Isolated restore required'; end if;
 if exists(select 1 from public.teams) then raise exception 'Empty synthetic fixture required'; end if;
end $$;
\set team '10000000-0000-4000-8000-000000000001'
\set other_team '10000000-0000-4000-8000-000000000002'
\set coach '20000000-0000-4000-8000-000000000001'
\set member_user '20000000-0000-4000-8000-000000000002'
\set group_user '20000000-0000-4000-8000-000000000003'
\set outsider_user '20000000-0000-4000-8000-000000000004'
\set team_room '30000000-0000-4000-8000-000000000001'
\set group_room '30000000-0000-4000-8000-000000000002'
\set album '40000000-0000-4000-8000-000000000001'
\set private_album '40000000-0000-4000-8000-000000000002'
\set object_path 'synthetic/team/photo.jpg'
\set uploader :member_user
\set outsider :outsider_user
insert into auth.users(id) values(:'coach'),(:'member_user'),(:'group_user'),(:'outsider_user');
insert into public.teams(id) values(:'team'),(:'other_team');
insert into public.team_members(team_id,user_id,role) values
(:'team',:'coach','coach'),(:'team',:'member_user','athlete'),(:'team',:'group_user','parent'),(:'other_team',:'outsider_user','athlete');
insert into public.chat_rooms(id,team_id,name,room_type,created_by) values
(:'team_room',:'team','Synthetic team','team',:'coach'),(:'group_room',:'team','Synthetic private group','group',:'coach');
insert into public.chat_room_members(team_id,room_id,user_id) values(:'team',:'group_room',:'coach'),(:'team',:'group_room',:'group_user');
insert into public.chat_messages(team_id,room_id,sender_id,body) values(:'team',:'group_room',:'coach','Synthetic private message');
insert into public.team_albums(id,team_id,room_id,title,created_by) values
(:'album',:'team',:'team_room','Synthetic team album',:'coach'),(:'private_album',:'team',:'group_room','Synthetic private album',:'coach');
insert into public.album_media(team_id,album_id,media_type,storage_path,file_name,file_size,uploaded_by,upload_state)
values(:'team',:'album','photo',:'object_path','photo.jpg',1024,:'uploader','ready');
commit;
\ir ../beta_chat_room_access_v1.sql
\ir ../beta_album_permissions_v1.sql
-- Quota test needs an empty media fixture; remove only this synthetic record.
begin;
delete from public.album_media where storage_path=:'object_path';
commit;
\ir ../beta_album_quota_v1.sql

\ir ../beta_album_lifecycle_v1.sql
