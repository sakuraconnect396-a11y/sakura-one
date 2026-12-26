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
insert into public.album_media(id,team_id,album_id,media_type,storage_path,file_name,file_size,uploaded_by,upload_state)
values(pg_temp.id(501),pg_temp.id(101),pg_temp.id(401),'photo','legacy-untagged','old.jpg',10,pg_temp.id(1),'ready');
insert into storage.objects values('sakura-albums','legacy-untagged','{"size":10,"mimetype":"image/jpeg"}');

-- Missing or forged consent cannot be added/uploaded by anyone.
set local role authenticated;
select set_config('request.jwt.claim.sub',pg_temp.id(1)::text,true);
select pg_temp.assert_ok(row_security_active('public.album_media') and row_security_active('public.team_albums') and row_security_active('storage.objects'),'RLS active after normal postmaster creation');
select pg_temp.assert_ok((select count(*) from public.album_media)=0,'legacy untagged hidden');
select pg_temp.assert_ok((select count(*) from public.team_albums)=1,'direct/other albums hidden');
select pg_temp.assert_ok((select count(*) from storage.objects)=0,'direct object read denied');
select pg_temp.denied(format('select public.set_album_internal_consent_v2(%L,%L,%L,true)',pg_temp.id(101),pg_temp.id(201),'photo'),'coach cannot consent on behalf');
select pg_temp.denied('select * from private.album_internal_consent_v2','direct consent table');
select pg_temp.denied(format('select private.reserve_album_with_subjects_v2(%L,%L,%L,%L,10,array[%L::uuid],true)',pg_temp.id(101),pg_temp.id(401),'photo','x',pg_temp.id(201)),'client cannot reserve directly');
reset role;
select set_config('request.jwt.claim.sub',pg_temp.id(1)::text,true);
select pg_temp.denied(format('select private.reserve_album_with_subjects_v2(%L,%L,%L,%L,10,array[%L::uuid],true)',pg_temp.id(101),pg_temp.id(401),'photo','x',pg_temp.id(201)),'missing consent');
select pg_temp.denied(format('select private.reserve_album_with_subjects_v2(%L,%L,%L,%L,10,array[]::uuid[],true)',pg_temp.id(101),pg_temp.id(401),'photo','x'),'empty subjects','22023');
select pg_temp.denied(format('select private.reserve_album_with_subjects_v2(%L,%L,%L,%L,10,array[%L::uuid,%L::uuid],true)',pg_temp.id(101),pg_temp.id(401),'photo','x',pg_temp.id(201),pg_temp.id(201)),'duplicate subjects','22023');
select pg_temp.denied(format('select private.reserve_album_with_subjects_v2(%L,%L,%L,%L,10,array[%L::uuid],false)',pg_temp.id(101),pg_temp.id(401),'photo','x',pg_temp.id(201)),'no attestation','22023');
select pg_temp.assert_ok((select count(*) from public.album_media)=1,'failed reservation did not consume quota');

set local role authenticated;
select set_config('request.jwt.claim.sub',pg_temp.id(2)::text,true);
select pg_temp.assert_ok(public.set_album_internal_consent_v2(pg_temp.id(101),pg_temp.id(201),'photo',true),'A consents');
select pg_temp.denied(format('select public.set_album_internal_consent_v2(%L,%L,%L,true)',pg_temp.id(101),pg_temp.id(202),'photo'),'athlete other subject');
select set_config('request.jwt.claim.sub',pg_temp.id(4)::text,true);
select pg_temp.assert_ok(public.set_album_internal_consent_v2(pg_temp.id(101),pg_temp.id(201),'photo',true),'guardian 1 consents');
select pg_temp.denied(format('select public.set_album_internal_consent_v2(%L,%L,%L,true)',pg_temp.id(101),pg_temp.id(202),'photo'),'unrelated guardian cannot consent');
reset role;
select set_config('request.jwt.claim.sub',pg_temp.id(1)::text,true);
select pg_temp.denied(format('select private.reserve_album_with_subjects_v2(%L,%L,%L,%L,10,array[%L::uuid],true)',pg_temp.id(101),pg_temp.id(401),'photo','x',pg_temp.id(201)),'second guardian missing');
set local role authenticated;
select set_config('request.jwt.claim.sub',pg_temp.id(6)::text,true);
select pg_temp.assert_ok(public.set_album_internal_consent_v2(pg_temp.id(101),pg_temp.id(201),'photo',true),'guardian 2 consents');
select set_config('request.jwt.claim.sub',pg_temp.id(3)::text,true);
select pg_temp.assert_ok(public.set_album_internal_consent_v2(pg_temp.id(101),pg_temp.id(202),'photo',true),'B consents');
select set_config('request.jwt.claim.sub',pg_temp.id(5)::text,true);
select pg_temp.assert_ok(public.set_album_internal_consent_v2(pg_temp.id(101),pg_temp.id(202),'photo',true),'B guardian consents');
reset role;
set local role authenticated;
select set_config('request.jwt.claim.sub',pg_temp.id(9)::text,true);
select pg_temp.assert_ok(public.set_album_internal_consent_v2(pg_temp.id(101),pg_temp.id(204),'photo',true),'guardianless athlete own choice recorded');
reset role;
select set_config('request.jwt.claim.sub',pg_temp.id(1)::text,true);
select pg_temp.denied(format('select private.reserve_album_with_subjects_v2(%L,%L,%L,%L,10,array[%L::uuid],true)',pg_temp.id(101),pg_temp.id(401),'photo','x',pg_temp.id(204)),'guardianless not inferred adult');
select pg_temp.denied(format('select private.reserve_album_with_subjects_v2(%L,%L,%L,%L,10,array[%L::uuid],true)',pg_temp.id(101),pg_temp.id(401),'video','x',pg_temp.id(201)),'photo consent not video');
select pg_temp.denied(format('select private.reserve_album_with_subjects_v2(%L,%L,%L,%L,10,array[%L::uuid,%L::uuid],true)',pg_temp.id(101),pg_temp.id(401),'photo','x',pg_temp.id(201),pg_temp.id(203)),'cross team subject');

-- Separate video consent can be granted independently. This savepoint
-- prevents the extra synthetic media from affecting the photo assertions.
savepoint independent_video;
set local role authenticated;
select set_config('request.jwt.claim.sub',pg_temp.id(2)::text,true);select public.set_album_internal_consent_v2(pg_temp.id(101),pg_temp.id(201),'video',true);
select set_config('request.jwt.claim.sub',pg_temp.id(4)::text,true);select public.set_album_internal_consent_v2(pg_temp.id(101),pg_temp.id(201),'video',true);
select set_config('request.jwt.claim.sub',pg_temp.id(6)::text,true);select public.set_album_internal_consent_v2(pg_temp.id(101),pg_temp.id(201),'video',true);
reset role;
select set_config('request.jwt.claim.sub',pg_temp.id(1)::text,true);
select set_config('test.video',private.reserve_album_with_subjects_v2(pg_temp.id(101),pg_temp.id(401),'video','private-original.mp4',10,array[pg_temp.id(201)],true)::text,true);
insert into storage.objects values('sakura-albums',current_setting('test.video')::jsonb->>'path','{"size":10,"mimetype":"video/mp4"}');
select pg_temp.assert_ok(private.finalize_album_upload_v1((current_setting('test.video')::jsonb->>'id')::uuid,pg_temp.id(1)),'video internal consent metadata verified');
set local role authenticated;
select pg_temp.assert_ok((select count(*) from public.album_media where media_type='video')=1,'video metadata visible when all allow');
select set_config('request.jwt.claim.sub',pg_temp.id(4)::text,true);select public.set_album_internal_consent_v2(pg_temp.id(101),pg_temp.id(201),'video',false);
select pg_temp.assert_ok((select count(*) from public.album_media)=0,'video withdrawal hides');
reset role;
rollback to savepoint independent_video;
release savepoint independent_video;
select set_config('request.jwt.claim.sub',pg_temp.id(1)::text,true);

-- Two subjects, all linked guardians independently consented.
select set_config('test.reserve',private.reserve_album_with_subjects_v2(pg_temp.id(101),pg_temp.id(401),'photo','private-original-name.jpg',10,array[pg_temp.id(201),pg_temp.id(202)],true)::text,true);
select set_config('test.pending',private.reserve_album_with_subjects_v2(pg_temp.id(101),pg_temp.id(401),'photo','x',10,array[pg_temp.id(201)],true)::text,true);
select pg_temp.assert_ok((select file_name='photo' from public.album_media where id=(current_setting('test.reserve')::jsonb->>'id')::uuid),'original file name discarded');
insert into storage.objects(bucket_id,name,metadata) values ('sakura-albums',current_setting('test.reserve')::jsonb->>'path','{"size":10,"mimetype":"image/jpeg"}'),('sakura-albums',current_setting('test.pending')::jsonb->>'path','{"size":10,"mimetype":"image/jpeg"}');
set local role authenticated;
select pg_temp.assert_ok((select count(*) from public.album_media)=0,'pending invisible');
reset role;
select pg_temp.assert_ok(private.finalize_album_upload_v1((current_setting('test.reserve')::jsonb->>'id')::uuid,pg_temp.id(1)),'all subjects valid finalize');
select pg_temp.assert_ok(private.finalize_album_upload_v1((current_setting('test.reserve')::jsonb->>'id')::uuid,pg_temp.id(1)),'ready idempotent after reauthorization');

set local role authenticated;
select pg_temp.assert_ok((select count(*) from public.album_media)=1,'coach ready consented only');
select pg_temp.assert_ok((select count(*) from storage.objects)=0,'no direct signed URL surface');
select set_config('request.jwt.claim.sub',pg_temp.id(2)::text,true);
select pg_temp.assert_ok((select count(*) from public.album_media)=1,'active athlete team read');
select set_config('request.jwt.claim.sub',pg_temp.id(5)::text,true);
select pg_temp.assert_ok((select count(*) from public.album_media)=1,'parent tagged child');
select set_config('request.jwt.claim.sub',pg_temp.id(7)::text,true);
select pg_temp.assert_ok((select count(*) from public.album_media)=0,'other team denied');
reset role;
set local role anon;
select pg_temp.denied('select * from public.album_media','anonymous metadata denied');
reset role;

-- Member upload must be explicitly enabled. Parent can upload only into
-- a scoped album with at least one of their own tagged children.
select set_config('request.jwt.claim.sub',pg_temp.id(2)::text,true);
select pg_temp.denied(format('select private.reserve_album_with_subjects_v2(%L,%L,%L,%L,10,array[%L::uuid],true)',pg_temp.id(101),pg_temp.id(401),'photo','x',pg_temp.id(201)),'member upload default OFF');
update public.teams set album_member_upload_enabled=true where id=pg_temp.id(101);
select pg_temp.assert_ok(private.reserve_album_with_subjects_v2(pg_temp.id(101),pg_temp.id(401),'photo','x',10,array[pg_temp.id(201)],true)->>'id' is not null,'member upload explicit ON');
select set_config('request.jwt.claim.sub',pg_temp.id(4)::text,true);
select pg_temp.denied(format('select private.reserve_album_with_subjects_v2(%L,%L,%L,%L,10,array[%L::uuid],true)',pg_temp.id(101),pg_temp.id(401),'photo','x',pg_temp.id(202)),'parent upload other child only');
select pg_temp.assert_ok(private.reserve_album_with_subjects_v2(pg_temp.id(101),pg_temp.id(401),'photo','x',10,array[pg_temp.id(201)],true)->>'id' is not null,'parent own tagged child upload ON');
select set_config('request.jwt.claim.sub',pg_temp.id(1)::text,true);
select pg_temp.denied(format('select private.reserve_album_with_subjects_v2(%L,%L,%L,%L,10,array[%L::uuid],true)',pg_temp.id(101),pg_temp.id(402),'photo','x',pg_temp.id(201)),'direct room disabled');
update public.chat_rooms set archived=true where id=pg_temp.id(301);
select pg_temp.denied(format('select private.reserve_album_with_subjects_v2(%L,%L,%L,%L,10,array[%L::uuid],true)',pg_temp.id(101),pg_temp.id(401),'photo','x',pg_temp.id(201)),'archived room upload denied');
set local role authenticated;
select pg_temp.assert_ok((select count(*) from public.album_media)=0,'archived room read denied');
reset role;
update public.chat_rooms set archived=false where id=pg_temp.id(301);
update public.teams set album_member_upload_enabled=false where id=pg_temp.id(101);

-- A single withdrawal hides group photo, blocks pending finalization, and
-- a later regrant cannot republish old frozen media.
set local role authenticated;
select set_config('request.jwt.claim.sub',pg_temp.id(4)::text,true);
select pg_temp.assert_ok(not public.set_album_internal_consent_v2(pg_temp.id(101),pg_temp.id(201),'photo',false),'revoke');
select pg_temp.assert_ok((select count(*) from public.album_media)=0,'guardian loses access');
select set_config('request.jwt.claim.sub',pg_temp.id(5)::text,true);
select pg_temp.assert_ok((select count(*) from public.album_media)=0,'other subject guardian also denied group photo');
reset role;
select set_config('request.jwt.claim.sub',pg_temp.id(1)::text,true);
select pg_temp.denied(format('select private.finalize_album_upload_v1(%L,%L)',current_setting('test.pending')::jsonb->>'id',pg_temp.id(1)),'revoked pending finalize');
set local role authenticated;
select set_config('request.jwt.claim.sub',pg_temp.id(4)::text,true);
select pg_temp.assert_ok(public.set_album_internal_consent_v2(pg_temp.id(101),pg_temp.id(201),'photo',true),'explicit regrant');
select pg_temp.assert_ok((select count(*) from public.album_media)=0,'old photo not resurrected');
reset role;
select set_config('request.jwt.claim.sub',pg_temp.id(1)::text,true);
select set_config('test.new',private.reserve_album_with_subjects_v2(pg_temp.id(101),pg_temp.id(401),'photo','x',10,array[pg_temp.id(201)],true)::text,true);
insert into storage.objects values('sakura-albums',current_setting('test.new')::jsonb->>'path','{"size":10,"mimetype":"image/jpeg"}');
select pg_temp.assert_ok(private.finalize_album_upload_v1((current_setting('test.new')::jsonb->>'id')::uuid,pg_temp.id(1)),'new photo allowed');
set local role authenticated;
select set_config('request.jwt.claim.sub',pg_temp.id(5)::text,true);
select pg_temp.assert_ok((select count(*) from public.album_media)=0,'parent other child no access to single subject');
select set_config('request.jwt.claim.sub',pg_temp.id(4)::text,true);
select pg_temp.assert_ok((select count(*) from public.album_media)=1,'own child new photo');
reset role;
delete from public.parent_links where parent_user_id=pg_temp.id(4) and athlete_id=pg_temp.id(201);
insert into public.parent_links values(pg_temp.id(101),pg_temp.id(201),pg_temp.id(4));
set local role authenticated;
select pg_temp.assert_ok((select count(*) from public.album_media)=0,'unlink/relink cannot restore old media');
reset role;
select set_config('request.jwt.claim.sub',pg_temp.id(1)::text,true);
select pg_temp.denied(format('select private.finalize_album_upload_v1(%L,%L)',current_setting('test.new')::jsonb->>'id',pg_temp.id(1)),'legacy ready idempotence cannot bypass revocation');
-- Cleanup authority continues without giving preview access.
select pg_temp.assert_ok(private.request_album_delete_v1((current_setting('test.new')::jsonb->>'id')::uuid) is not null,'coach may remove hidden media');
select pg_temp.assert_ok((select upload_state from public.album_media where id=(current_setting('test.new')::jsonb->>'id')::uuid)='failed','cleanup hides before object deletion');

-- Fresh consents, then suspension, reactivation and membership re-add all fail closed.
set local role authenticated;
select set_config('request.jwt.claim.sub',pg_temp.id(2)::text,true);select public.set_album_internal_consent_v2(pg_temp.id(101),pg_temp.id(201),'photo',true);
select set_config('request.jwt.claim.sub',pg_temp.id(4)::text,true);select public.set_album_internal_consent_v2(pg_temp.id(101),pg_temp.id(201),'photo',true);
select set_config('request.jwt.claim.sub',pg_temp.id(6)::text,true);select public.set_album_internal_consent_v2(pg_temp.id(101),pg_temp.id(201),'photo',true);
reset role;
select set_config('request.jwt.claim.sub',pg_temp.id(1)::text,true);
select set_config('test.pause',private.reserve_album_with_subjects_v2(pg_temp.id(101),pg_temp.id(401),'photo','x',10,array[pg_temp.id(201)],true)::text,true);
insert into storage.objects values('sakura-albums',current_setting('test.pause')::jsonb->>'path','{"size":10,"mimetype":"image/jpeg"}');
select pg_temp.assert_ok(private.finalize_album_upload_v1((current_setting('test.pause')::jsonb->>'id')::uuid,pg_temp.id(1)),'fresh after relink');
update public.athletes set status='paused' where id=pg_temp.id(201);
set local role authenticated;
select set_config('request.jwt.claim.sub',pg_temp.id(2)::text,true);
select pg_temp.assert_ok((select count(*) from public.team_albums)=0,'paused athlete album access revoked');
reset role;
update public.athletes set status='active' where id=pg_temp.id(201);
set local role authenticated;
select pg_temp.assert_ok((select count(*) from public.album_media)=0,'reactivation does not republish');
reset role;
-- Consent for another subject then guardian membership removal/re-add.
delete from public.team_members where team_id=pg_temp.id(101) and user_id=pg_temp.id(5) and role='parent';
insert into public.team_members(team_id,user_id,role) values(pg_temp.id(101),pg_temp.id(5),'parent');
select set_config('request.jwt.claim.sub',pg_temp.id(1)::text,true);
select pg_temp.denied(format('select private.reserve_album_with_subjects_v2(%L,%L,%L,%L,10,array[%L::uuid],true)',pg_temp.id(101),pg_temp.id(401),'photo','x',pg_temp.id(202)),'rejoined guardian must consent again');

rollback;
\echo PASS: multi-subject, photo/video, two guardians, default deny, private storage, revoke/regrant/relink/pause, RLS scope and cleanup
