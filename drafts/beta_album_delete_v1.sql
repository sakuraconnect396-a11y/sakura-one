-- Isolated rehearsal only; trusted worker must delete objects via Storage API.
begin;
do $$ begin
 if current_database() <> 'upgraded_restore' or current_setting('sakura.isolated_beta_fixture',true) is distinct from 'true' then
 raise exception 'Isolated restore required'; end if;
end $$;
create function private.request_album_delete_v1(p_id uuid)
returns text language plpgsql security definer set search_path='' as $$
declare m public.album_media%rowtype;
begin
 select * into m from public.album_media where id=p_id for update;
 if not found or auth.uid() is null or not coalesce(public.can_delete_album_media(m.storage_path),false) then
 raise exception 'Access denied' using errcode='42501'; end if;
 update public.album_media set upload_state='failed' where id=p_id;
 return m.storage_path;
end $$;
create function private.release_album_quota_v1(p_id uuid)
returns boolean language plpgsql security definer set search_path='' as $$
declare m public.album_media%rowtype;
begin
 select * into m from public.album_media where id=p_id for update;
 if not found then return true; end if;
 if m.upload_state<>'failed' then return false; end if;
 if exists(select 1 from storage.objects where bucket_id='sakura-albums'
 and (name=m.storage_path or name=m.thumbnail_path)) then return false; end if;
 delete from public.album_media where id=p_id;
 return found;
end $$;
revoke all on function private.request_album_delete_v1(uuid),private.release_album_quota_v1(uuid) from public,anon,authenticated;
-- No client grants. Worker integration must prevent object recreation during
-- deletion, verify API success and handle retries before activation.
commit;
