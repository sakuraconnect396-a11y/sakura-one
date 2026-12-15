-- Isolated rehearsal only. Trusted backend must independently inspect actual file content.
begin;
do $$ begin
 if current_database() <> 'upgraded_restore' or current_setting('sakura.isolated_beta_fixture',true) is distinct from 'true' then
 raise exception 'Isolated restore required'; end if;
end $$;
create function private.finalize_album_upload_v1(p_id uuid,p_verified_user uuid)
returns boolean language plpgsql security definer set search_path='' as $$
declare m public.album_media%rowtype; obj jsonb;
begin
 if auth.uid() is null or auth.uid() is distinct from p_verified_user then
 raise exception 'Access denied' using errcode='42501'; end if;
 select * into m from public.album_media where id=p_id for update;
 if not found or m.uploaded_by is distinct from p_verified_user or
 not coalesce(public.can_upload_album_media(m.team_id,m.album_id),false) then
 raise exception 'Access denied' using errcode='42501'; end if;
 if m.upload_state='ready' then return true; end if;
 if m.upload_state<>'pending' or m.created_at < now()-interval '24 hours' then return false; end if;
 select metadata into obj from storage.objects where bucket_id='sakura-albums' and name=m.storage_path;
 if not found or obj is null or coalesce(obj->>'size','') !~ '^[0-9]{1,15}$' then return false; end if;
 if (obj->>'size')::bigint <> m.file_size then return false; end if;
 if not coalesce(case m.media_type when 'photo' then obj->>'mimetype' in ('image/jpeg','image/png','image/webp','image/heic','image/heif') when 'video' then obj->>'mimetype' in ('video/mp4','video/quicktime') else false end,false) then return false; end if;
 update public.album_media set upload_state='ready' where id=p_id and upload_state='pending';
 return found;
end $$;
revoke all on function private.finalize_album_upload_v1(uuid,uuid) from public,anon,authenticated;
-- No client activation: MIME metadata is not content verification.
-- Trusted invocation, quotas, storage lifecycle and concurrency tests remain required.
commit;
