-- Synthetic permission tests; run only in disposable upgraded_restore database.
\set ON_ERROR_STOP on
begin;
do $$ begin
 if current_database()<>'upgraded_restore' or current_setting('sakura.isolated_beta_fixture',true) is distinct from 'true'
 then raise exception 'Isolated restore required';end if;
end $$;
create function pg_temp.assert_ok(ok boolean,label text) returns void language plpgsql as $$begin if ok is distinct from true then raise exception 'FAIL %',label;end if;end$$;
create function pg_temp.denied(q text,label text,expected text default '42501') returns void language plpgsql as $$begin
 begin execute q;exception when others then if sqlstate=expected then return;else raise;end if;end;
 raise exception 'FAIL unexpectedly allowed %',label;
end$$;
create function pg_temp.id(n int) returns uuid language sql immutable as $$select ('99999999-9999-4999-8999-'||lpad(n::text,12,'0'))::uuid$$;
insert into auth.users select pg_temp.id(i) from generate_series(1,9)i;
insert into public.teams(id) values(pg_temp.id(101)),(pg_temp.id(102));
insert into public.team_members(team_id,user_id,role) values
(pg_temp.id(101),pg_temp.id(1),'coach'),(pg_temp.id(101),pg_temp.id(2),'athlete'),(pg_temp.id(101),pg_temp.id(3),'athlete'),
(pg_temp.id(101),pg_temp.id(4),'parent'),(pg_temp.id(101),pg_temp.id(5),'parent'),(pg_temp.id(101),pg_temp.id(6),'parent'),
(pg_temp.id(102),pg_temp.id(7),'coach'),(pg_temp.id(102),pg_temp.id(8),'athlete'),(pg_temp.id(101),pg_temp.id(9),'athlete');
insert into public.athletes(team_id,id,user_id,status,name) values
(pg_temp.id(101),pg_temp.id(201),pg_temp.id(2),'active','架空A'),(pg_temp.id(101),pg_temp.id(202),pg_temp.id(3),'active','架空B'),
(pg_temp.id(102),pg_temp.id(203),pg_temp.id(8),'active','架空C'),(pg_temp.id(101),pg_temp.id(204),pg_temp.id(9),'active','架空未確認');
insert into public.parent_links values(pg_temp.id(101),pg_temp.id(201),pg_temp.id(4)),(pg_temp.id(101),pg_temp.id(201),pg_temp.id(6)),(pg_temp.id(101),pg_temp.id(202),pg_temp.id(5));
insert into public.chat_rooms(id,team_id,name,room_type,created_by) values
(pg_temp.id(301),pg_temp.id(101),'架空全体','team',pg_temp.id(1)),(pg_temp.id(302),pg_temp.id(101),'架空個別','direct',pg_temp.id(1)),(pg_temp.id(303),pg_temp.id(102),'架空別','team',pg_temp.id(7));
insert into public.chat_room_members(team_id,room_id,user_id) values(pg_temp.id(101),pg_temp.id(302),pg_temp.id(1));
insert into public.team_albums(id,team_id,room_id,title,created_by) values
(pg_temp.id(401),pg_temp.id(101),pg_temp.id(301),'架空アルバム',pg_temp.id(1)),(pg_temp.id(402),pg_temp.id(101),pg_temp.id(302),'架空個別',pg_temp.id(1)),(pg_temp.id(403),pg_temp.id(102),pg_temp.id(303),'架空別',pg_temp.id(7));

insert into public.chat_rooms(id,team_id,name,room_type,created_by) values(pg_temp.id(304),pg_temp.id(101),'架空グループ','group',pg_temp.id(1));
insert into public.chat_room_members(team_id,room_id,user_id) values(pg_temp.id(101),pg_temp.id(304),pg_temp.id(1)),(pg_temp.id(101),pg_temp.id(304),pg_temp.id(2));
insert into public.team_albums(id,team_id,room_id,title,created_by) values(pg_temp.id(404),pg_temp.id(101),pg_temp.id(304),'架空グループアルバム',pg_temp.id(1));
-- Legacy and pending records must remain hidden; coach can create without consent.
insert into public.album_media(id,team_id,album_id,media_type,storage_path,file_name,file_size,uploaded_by,upload_state)
values(pg_temp.id(501),pg_temp.id(101),pg_temp.id(401),'photo','legacy','old.jpg',10,pg_temp.id(1),'ready');
select set_config('request.jwt.claim.sub',pg_temp.id(1)::text,true);
select set_config('test.photo',private.reserve_team_photo_v3(pg_temp.id(101),pg_temp.id(401),10)::text,true);
select set_config('test.pending',private.reserve_team_photo_v3(pg_temp.id(101),pg_temp.id(401),10)::text,true);
insert into storage.objects values('sakura-albums',current_setting('test.photo')::jsonb->>'path','{"size":10,"mimetype":"image/jpeg"}');
set local role authenticated;
select pg_temp.assert_ok(row_security_active('public.album_media') and row_security_active('public.team_albums') and row_security_active('storage.objects'),'real RLS active');
select pg_temp.assert_ok((select count(id) from public.album_media)=0,'legacy and pending hidden');
select pg_temp.assert_ok((select count(id) from public.team_albums)=2,'team/group album only');
select pg_temp.assert_ok((select count(*) from storage.objects)=0,'direct object read blocked');
select pg_temp.denied('select storage_path from public.album_media','path not client accessible');
select pg_temp.denied('select * from private.album_verified_photo_v3','private hash inaccessible');
select pg_temp.denied(format('select private.reserve_team_photo_v3(%L,%L,10)',pg_temp.id(101),pg_temp.id(401)),'client reserve denied');
reset role;
select pg_temp.assert_ok(not private.finalize_team_photo_v3((current_setting('test.photo')::jsonb->>'id')::uuid,pg_temp.id(1),'v1',11,repeat('a',64)),'wrong size rejected');
select pg_temp.assert_ok(not private.finalize_team_photo_v3((current_setting('test.photo')::jsonb->>'id')::uuid,pg_temp.id(1),'v1',10,'bad'),'bad hash rejected');
select pg_temp.assert_ok(private.finalize_team_photo_v3((current_setting('test.photo')::jsonb->>'id')::uuid,pg_temp.id(1),'v1',10,repeat('a',64)),'trusted synthetic verified photo ready');
select pg_temp.assert_ok(not private.finalize_team_photo_v3((current_setting('test.photo')::jsonb->>'id')::uuid,pg_temp.id(1),'v2',10,repeat('a',64)),'generation cannot change on retry');
select pg_temp.assert_ok((select count(*) from private.authorized_team_photo_v3(pg_temp.id(101),pg_temp.id(401),(current_setting('test.photo')::jsonb->>'id')::uuid,pg_temp.id(1)))=1,'trusted metadata returned');
set local role authenticated;
select pg_temp.assert_ok((select count(id) from public.album_media)=1,'coach verified photo only');
select pg_temp.assert_ok((select count(*) from storage.objects)=0,'ready direct read denied');
select set_config('request.jwt.claim.sub',pg_temp.id(2)::text,true);
select pg_temp.assert_ok((select count(id) from public.album_media)=1,'athlete reads team photo');
select pg_temp.assert_ok(not public.can_upload_album_media(pg_temp.id(101),pg_temp.id(401)),'athlete cannot post');
select pg_temp.assert_ok((select count(id) from public.team_albums where id=pg_temp.id(404))=1,'group member sees group');
select set_config('request.jwt.claim.sub',pg_temp.id(4)::text,true);
select pg_temp.assert_ok((select count(id) from public.album_media)=1,'linked parent reads team photo');
select pg_temp.assert_ok((select count(id) from public.team_albums where id=pg_temp.id(404))=0,'non-group member does not see group');
select pg_temp.assert_ok(not public.can_delete_album_media(current_setting('test.photo')::jsonb->>'path'),'parent cannot delete');
select set_config('request.jwt.claim.sub',pg_temp.id(9)::text,true);
select pg_temp.assert_ok((select count(id) from public.album_media)=1,'guardianless athlete no consent gate');
select set_config('request.jwt.claim.sub',pg_temp.id(7)::text,true);
select pg_temp.assert_ok((select count(id) from public.album_media)=0,'other team denied');
reset role;
delete from public.chat_room_members where user_id=pg_temp.id(2);
set local role authenticated;
select set_config('request.jwt.claim.sub',pg_temp.id(2)::text,true);
select pg_temp.assert_ok((select count(id) from public.team_albums where id=pg_temp.id(404))=0,'removed group member denied');
reset role;
delete from public.team_members where user_id=pg_temp.id(9);
set local role authenticated;
select set_config('request.jwt.claim.sub',pg_temp.id(9)::text,true);
select pg_temp.assert_ok((select count(id) from public.album_media)=0,'removed membership denied');
reset role;
set local role anon;
select pg_temp.denied('select id from public.album_media','anonymous denied');
reset role;
delete from public.parent_links where parent_user_id=pg_temp.id(4);
set local role authenticated;
select set_config('request.jwt.claim.sub',pg_temp.id(4)::text,true);
select pg_temp.assert_ok((select count(id) from public.album_media)=0,'unlinked parent denied');
reset role;
update public.athletes set status='paused' where user_id=pg_temp.id(2);
set local role authenticated;
select set_config('request.jwt.claim.sub',pg_temp.id(2)::text,true);
select pg_temp.assert_ok((select count(id) from public.album_media)=0,'paused athlete denied');
select set_config('request.jwt.claim.sub',pg_temp.id(6)::text,true);
select pg_temp.assert_ok((select count(id) from public.album_media)=0,'paused only-child parent denied');
reset role;
select set_config('request.jwt.claim.sub',pg_temp.id(1)::text,true);
select pg_temp.denied(format('select private.reserve_team_photo_v3(%L,%L,1048577)',pg_temp.id(101),pg_temp.id(401)),'too large','22023');
select pg_temp.denied(format('select private.reserve_team_photo_v3(%L,%L,10)',pg_temp.id(101),pg_temp.id(402)),'direct scope denied');
update public.chat_rooms set archived=true where id=pg_temp.id(301);
set local role authenticated;
select pg_temp.assert_ok((select count(id) from public.album_media)=0,'archived denied');
reset role;
update public.chat_rooms set archived=false where id=pg_temp.id(301);
select pg_temp.assert_ok(private.request_album_delete_v1((current_setting('test.photo')::jsonb->>'id')::uuid)=current_setting('test.photo')::jsonb->>'path','coach requests deletion');
set local role authenticated;
select pg_temp.assert_ok((select count(id) from public.album_media)=0,'deleted photo hidden');
reset role;
rollback;
select 'PASS team-only album photo SQL rehearsal (no consent setting)';
