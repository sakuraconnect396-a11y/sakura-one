-- 使い捨てDB専用。保護者同意の撤回が、アルバムの閲覧・投稿・署名URL発行の前提に
-- 効いているかを検証する。署名URL自体はStorage APIが発行するため、ここで見るのは
-- 「RLSで行が返らないこと」（= APIが署名を作れない前提）まで。実バケットは対象外。
begin;
set local test.team='00000000-0000-0000-0000-000000000001';

insert into public.teams(id,name,album_member_upload_enabled) values
 ('00000000-0000-0000-0000-000000000001','Fixture',true),
 ('00000000-0000-0000-0000-000000000002','Other',true);
insert into public.team_members(team_id,user_id,role) values
 ('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000001','coach'),
 ('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000002','athlete'),
 ('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000003','parent'),
 ('00000000-0000-0000-0000-000000000002','10000000-0000-0000-0000-000000000009','coach');
insert into public.athletes(id,team_id,status,name) values
 ('20000000-0000-0000-0000-000000000002','00000000-0000-0000-0000-000000000001','active','Fixture A'),
 ('20000000-0000-0000-0000-000000000003','00000000-0000-0000-0000-000000000001','active','Fixture B');
insert into public.parent_links(team_id,athlete_id,parent_user_id) values
 ('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000002','10000000-0000-0000-0000-000000000003');
insert into public.chat_rooms(team_id,id,room_type) values
 ('00000000-0000-0000-0000-000000000001','91000000-0000-0000-0000-000000000001','team');
insert into public.team_albums(team_id,id,room_id) values
 ('00000000-0000-0000-0000-000000000001','91000000-0000-0000-0000-000000000002','91000000-0000-0000-0000-000000000001'),
 ('00000000-0000-0000-0000-000000000001','91000000-0000-0000-0000-000000000003','91000000-0000-0000-0000-000000000001');
insert into public.album_media(team_id,album_id,storage_path,uploaded_by,athlete_id) values
 ('00000000-0000-0000-0000-000000000001','91000000-0000-0000-0000-000000000002','a-subject','10000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000002'),
 ('00000000-0000-0000-0000-000000000001','91000000-0000-0000-0000-000000000003','b-subject','10000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000003');
insert into public.media_consents(team_id,athlete_id) values
 ('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000002'),
 ('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000003');
insert into storage.objects(bucket_id,name) values
 ('sakura-albums','a-subject'),('sakura-albums','b-subject'),('other-bucket','a-subject');

-- 主体・期待するメディア行数・期待する storage.objects 行数・投稿可否・同意行の見え方
create function pg_temp.expect(actor uuid,media bigint,objects bigint,upload boolean,
  consents bigint,label text) returns void language plpgsql security invoker as $$
declare got_media bigint; got_objects bigint; got_consents bigint;
begin
  perform set_config('request.jwt.claim.sub',actor::text,true);
  select count(*) into got_media from public.album_media;
  select count(*) into got_objects from storage.objects;
  select count(*) into got_consents from public.media_consents;
  if got_media is distinct from media then
    raise exception 'album_media rows for % : expected % got %',label,media,got_media;
  end if;
  if got_objects is distinct from objects then
    raise exception 'storage.objects rows for % : expected % got %',label,objects,got_objects;
  end if;
  if got_consents is distinct from consents then
    raise exception 'media_consents rows for % : expected % got %',label,consents,got_consents;
  end if;
  if public.can_upload_album_media('00000000-0000-0000-0000-000000000001'::uuid,
       '91000000-0000-0000-0000-000000000002'::uuid,'20000000-0000-0000-0000-000000000002'::uuid)
     is distinct from upload then
    raise exception 'upload for % : expected %',label,upload;
  end if;
end $$;

set local role authenticated;
-- 同意が有効な間: コーチは2件、保護者は自分の子1件、別チームは0件。
select pg_temp.expect('10000000-0000-0000-0000-000000000001',2,2,true,2,'coach before revocation');
select pg_temp.expect('10000000-0000-0000-0000-000000000003',1,1,true,1,'linked parent before revocation');
select pg_temp.expect('10000000-0000-0000-0000-000000000009',0,0,false,0,'other team');
reset role;

-- 保護者同意を撤回する。行は削除しない。
update public.media_consents set revoked_at=now()
 where athlete_id='20000000-0000-0000-0000-000000000002';

set local role authenticated;
-- 撤回後: 保護者は該当メディアを見られず、投稿もできない。コーチは管理のため閲覧は2件のまま、
-- ただし同意のない投稿はコーチでも不可（未成年者の既定は非公開）。
select pg_temp.expect('10000000-0000-0000-0000-000000000003',0,0,false,1,'linked parent after revocation');
select pg_temp.expect('10000000-0000-0000-0000-000000000002',0,0,false,0,'athlete after revocation');
select pg_temp.expect('10000000-0000-0000-0000-000000000001',2,2,false,2,'coach after revocation');
reset role;

-- 兄弟にも紐付く保護者は、同意が有効な兄弟の行だけを見られる。
insert into public.parent_links(team_id,athlete_id,parent_user_id) values
 ('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000003','10000000-0000-0000-0000-000000000003');
set local role authenticated;
select pg_temp.expect('10000000-0000-0000-0000-000000000003',1,1,false,2,'parent with sibling after revocation');
reset role;

-- 同意行が存在しない選手のメディアは、保護者にも選手本人にも見えない。
insert into public.album_media(team_id,album_id,storage_path,uploaded_by,athlete_id) values
 ('00000000-0000-0000-0000-000000000001','91000000-0000-0000-0000-000000000003','no-consent-row','10000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000003');
delete from public.media_consents where athlete_id='20000000-0000-0000-0000-000000000003';
set local role authenticated;
select pg_temp.expect('10000000-0000-0000-0000-000000000003',0,0,false,1,'missing consent row');

-- 休会した選手のメディアも保護者には見えない（紐付けが有効でないため）。
reset role;
update public.athletes set status='paused' where id='20000000-0000-0000-0000-000000000003';
set local role authenticated;
select pg_temp.expect('10000000-0000-0000-0000-000000000003',0,0,false,1,'paused subject');
reset role;
-- Restore consent independently, then verify suspension alone denies access.
insert into public.media_consents(team_id,athlete_id) values
 ('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000003');
set local role authenticated;
select pg_temp.expect('10000000-0000-0000-0000-000000000003',0,0,false,1,'paused with valid consent');
reset role;
update public.athletes set status='active' where id='20000000-0000-0000-0000-000000000003';
set local role authenticated;
select pg_temp.expect('10000000-0000-0000-0000-000000000003',2,1,false,2,'reactivated sibling');
reset role;
delete from public.parent_links where athlete_id='20000000-0000-0000-0000-000000000003';
set local role authenticated;
select pg_temp.expect('10000000-0000-0000-0000-000000000003',0,0,false,1,'unlinked sibling');
reset role;
commit;
