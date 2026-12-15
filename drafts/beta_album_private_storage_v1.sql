-- Isolated Supabase-compatible restore only. No live storage changes.
begin;
do $$ begin
 if current_database() <> 'upgraded_restore' or current_setting('sakura.isolated_beta_fixture',true) is distinct from 'true' then
 raise exception 'Isolated restore required'; end if;
 if to_regclass('storage.buckets') is null or to_regclass('storage.objects') is null then
 raise exception 'Storage fixture required'; end if;
 if exists(select 1 from storage.buckets where id='sakura-albums') then
 raise exception 'Existing album bucket requires manual policy review'; end if;
 if not exists(select 1 from pg_class where oid='storage.objects'::regclass and relrowsecurity) then
 raise exception 'Storage RLS required'; end if;
end $$;
insert into storage.buckets(id,name,public) values('sakura-albums','sakura-albums',false);
-- Restrictive policy also constrains any pre-existing permissive SELECT policies.
create policy sakura_album_read_guard_v1 on storage.objects as restrictive for select to public
using(bucket_id <> 'sakura-albums' or (
 auth.uid() is not null and exists(
 select 1 from public.album_media m join public.team_albums a on a.team_id=m.team_id and a.id=m.album_id
 where m.storage_path=objects.name and public.can_access_chat(a.team_id,a.room_id))));
create policy sakura_album_read_v1 on storage.objects for select to authenticated
using(bucket_id='sakura-albums' and exists(
 select 1 from public.album_media m join public.team_albums a on a.team_id=m.team_id and a.id=m.album_id
 where m.storage_path=objects.name and public.can_access_chat(a.team_id,a.room_id)));
-- Fail closed for writes until metadata registration and object lifecycle are verified.
create policy sakura_album_insert_guard_v1 on storage.objects as restrictive for insert to public
with check(bucket_id <> 'sakura-albums');
create policy sakura_album_update_guard_v1 on storage.objects as restrictive for update to public
using(bucket_id <> 'sakura-albums') with check(bucket_id <> 'sakura-albums');
create policy sakura_album_delete_guard_v1 on storage.objects as restrictive for delete to public
using(bucket_id <> 'sakura-albums');
-- Thumbnails remain inaccessible until independently validated.
-- Service-role bypass and signed URL expiry require separate integration tests.
commit;
