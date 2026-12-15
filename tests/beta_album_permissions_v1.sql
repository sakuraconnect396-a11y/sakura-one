-- Synthetic fixtures only: team, album, coach, uploader, outsider, object_path.
\set ON_ERROR_STOP on
begin;
do $$ begin
 if current_database() <> 'upgraded_restore' or current_setting('sakura.isolated_beta_fixture',true) is distinct from 'true' then raise exception 'Isolated restore required'; end if;
end $$;
select set_config('test.team', :'team',true),set_config('test.album', :'album',true),
set_config('test.coach', :'coach',true),set_config('test.uploader', :'uploader',true),
set_config('test.outsider', :'outsider',true),set_config('test.path', :'object_path',true);
update public.teams set album_member_upload_enabled=false where id=current_setting('test.team')::uuid;
set local role authenticated;
select set_config('request.jwt.claim.sub',current_setting('test.coach'),true);
do $$ begin
 if public.can_upload_album_media(current_setting('test.team')::uuid,current_setting('test.album')::uuid) is distinct from true then raise exception 'Coach upload denied'; end if;
 if public.can_delete_album_media(current_setting('test.path')) is distinct from true then raise exception 'Coach deletion denied'; end if;
end $$;
select set_config('request.jwt.claim.sub',current_setting('test.uploader'),true);
do $$ begin
 if public.can_upload_album_media(current_setting('test.team')::uuid,current_setting('test.album')::uuid) is distinct from false then raise exception 'Disabled member upload allowed'; end if;
 if public.can_delete_album_media(current_setting('test.path')) is distinct from true then raise exception 'Owner deletion denied'; end if;
end $$;
reset role;
update public.teams set album_member_upload_enabled=true where id=current_setting('test.team')::uuid;
set local role authenticated;
do $$ begin
 if public.can_upload_album_media(current_setting('test.team')::uuid,current_setting('test.album')::uuid) is distinct from true then raise exception 'Enabled member upload denied'; end if;
end $$;
select set_config('request.jwt.claim.sub',current_setting('test.outsider'),true);
do $$ begin
 if public.can_upload_album_media(current_setting('test.team')::uuid,current_setting('test.album')::uuid) is distinct from false then raise exception 'Outsider upload allowed'; end if;
 if public.can_delete_album_media(current_setting('test.path')) is distinct from false then raise exception 'Outsider deletion allowed'; end if;
end $$;
rollback;
\echo PASS: album permission assertions
