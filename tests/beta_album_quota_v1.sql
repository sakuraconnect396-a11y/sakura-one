\set ON_ERROR_STOP on
-- Requires synthetic team, album and uploader UUIDs in an empty album fixture.
begin;
do $$ begin
 if current_database() <> 'upgraded_restore' or current_setting('sakura.isolated_beta_fixture',true) is distinct from 'true' then raise exception 'Isolated restore required'; end if;
 if exists(select 1 from public.album_media) then raise exception 'Empty media fixture required'; end if;
end $$;
select set_config('test.team', :'team',true),set_config('test.album', :'album',true),set_config('test.uploader', :'uploader',true);
do $$
declare t uuid:=current_setting('test.team')::uuid; a uuid:=current_setting('test.album')::uuid; u uuid:=current_setting('test.uploader')::uuid;
begin
 insert into public.album_media(team_id,album_id,uploaded_by,media_type,storage_path,file_name,file_size)
 values(t,a,u,'video','quota-test/1','one.mp4',20971520),(t,a,u,'video','quota-test/2','two.mp4',20971520),(t,a,u,'video','quota-test/5','five.mp4',20971520),(t,a,u,'video','quota-test/6','six.mp4',20971520),(t,a,u,'video','quota-test/7','seven.mp4',20971520);
 begin
 insert into public.album_media(team_id,album_id,uploaded_by,media_type,storage_path,file_name,file_size)
 values(t,a,u,'photo','quota-test/3','three.jpg',1);
 raise exception 'Team quota not enforced';
 exception when check_violation then
 if sqlerrm <> 'Album storage quota exceeded' then raise; end if;
 end;
 begin
 insert into public.album_media(team_id,album_id,uploaded_by,media_type,storage_path,file_name,file_size)
 values(t,a,u,'video','quota-test/4','four.mp4',20971521);
 raise exception 'File quota not enforced';
 exception when invalid_parameter_value then
 if sqlerrm <> 'Invalid file size' then raise; end if;
 end;
end $$;
rollback;
\echo PASS: file and team quota boundaries
