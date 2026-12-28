-- Isolated alternative to subject-consent v2, not a migration.
-- Apply after the base album rehearsal and roster fixture, NEVER after v2.
begin;
do $$ begin
 if current_database()<>'upgraded_restore' or current_setting('sakura.isolated_beta_fixture',true) is distinct from 'true'
 or to_regclass('private.album_internal_consent_v2') is not null
 then raise exception 'Fresh isolated base required';end if;
end $$;
create function private.album_team_active_v3(t uuid)
returns boolean language sql stable security definer set search_path='' as $$
 select auth.uid() is not null and exists(
 select 1 from public.team_members m where m.team_id=t and m.user_id=auth.uid() and (
 m.role='coach' or (m.role='athlete' and exists(select 1 from public.athletes a where a.team_id=t and a.user_id=m.user_id and a.status='active'))
 or (m.role='parent' and exists(select 1 from public.parent_links l join public.athletes a on a.team_id=l.team_id and a.id=l.athlete_id where l.team_id=t and l.parent_user_id=m.user_id and a.status='active'))))
$$;
create function private.album_team_scope_v3(t uuid,al uuid)
returns boolean language sql stable security definer set search_path='' as $$
 select private.album_team_active_v3(t) and exists(
 select 1 from public.team_albums a join public.chat_rooms r on r.team_id=a.team_id and r.id=a.room_id
 where a.team_id=t and a.id=al and not r.archived and r.room_type<>'direct' and public.can_access_chat(t,r.id))
$$;
create or replace function public.can_upload_album_media(p_team_id uuid,p_album_id uuid)
returns boolean language sql stable security definer set search_path='' as $$
 select private.album_team_scope_v3(p_team_id,p_album_id) and public.is_team_coach(p_team_id)
$$;
create or replace function public.can_delete_album_media(p_storage_path text)
returns boolean language sql stable security definer set search_path='' as $$
 select exists(select 1 from public.album_media m where m.storage_path=p_storage_path
 and private.album_team_scope_v3(m.team_id,m.album_id) and public.is_team_coach(m.team_id))
$$;
-- Only a trusted decoder/object worker may mark a content-verified photo.
-- The worker must bind these claims to the actual immutable Storage generation.
create table private.album_verified_photo_v3(
 media_id uuid primary key references public.album_media(id) on delete cascade,
 object_version text not null check(length(object_version) between 1 and 256),
 byte_size bigint not null check(byte_size between 1 and 1048576),
 sha256 text not null check(sha256 ~ '^[0-9a-f]{64}$')
);
alter table private.album_verified_photo_v3 enable row level security;
revoke all on private.album_verified_photo_v3 from public,anon,authenticated;
create function private.album_photo_visible_v3(t uuid,al uuid,mid uuid)
returns boolean language sql stable security definer set search_path='' as $$
 select private.album_team_scope_v3(t,al) and exists(
 select 1 from public.album_media m join private.album_verified_photo_v3 v on v.media_id=m.id
 where m.team_id=t and m.album_id=al and m.id=mid and m.upload_state='ready' and m.media_type='photo'
 and m.file_size=v.byte_size and m.storage_path=t::text||'/'||al::text||'/'||mid::text)
$$;
create policy album_team_scope_guard_v3 on public.team_albums as restrictive for select to authenticated using(private.album_team_scope_v3(team_id,id));
create policy album_team_photo_guard_v3 on public.album_media as restrictive for select to authenticated using(private.album_photo_visible_v3(team_id,album_id,id));
create policy album_team_edit_guard_v3 on public.team_albums as restrictive for update to authenticated
 using(private.album_team_scope_v3(team_id,id) and public.is_team_coach(team_id)) with check(private.album_team_scope_v3(team_id,id) and public.is_team_coach(team_id));
-- Direct object reads (including creation of signed URLs) are never a client interface.
drop policy sakura_album_read_v1 on storage.objects;
drop policy sakura_album_read_guard_v1 on storage.objects;
create policy album_team_storage_deny_v3 on storage.objects as restrictive for select to public using(bucket_id<>'sakura-albums');
-- Hide raw paths and other internal columns; grant only the gallery's safe fields.
revoke select on public.album_media from authenticated;
grant select(id,team_id,album_id,media_type,file_name,file_size,created_at,upload_state) on public.album_media to authenticated;
-- No old metadata-only finalize or unconstrained old reserve in this alternative.
drop function private.finalize_album_upload_v1(uuid,uuid);
drop function public.reserve_album_upload_v1(uuid,uuid,text,text,bigint);
create function private.reserve_team_photo_v3(t uuid,al uuid,sz bigint)
returns jsonb language plpgsql security definer set search_path='' as $$
declare mid uuid:=gen_random_uuid(); path text;
begin
 if not coalesce(public.can_upload_album_media(t,al),false) then raise exception 'Access denied' using errcode='42501';end if;
 if sz is null or sz not between 1 and 1048576 then raise exception 'Invalid size' using errcode='22023';end if;
 path:=t::text||'/'||al::text||'/'||mid::text;
 insert into public.album_media(id,team_id,album_id,media_type,storage_path,file_name,file_size,uploaded_by)
 values(mid,t,al,'photo',path,'写真',sz,auth.uid());
 return jsonb_build_object('id',mid,'path',path);
end $$;
create function private.finalize_team_photo_v3(mid uuid,actor uuid,ver text,sz bigint,digest text)
returns boolean language plpgsql security definer set search_path='' as $$
declare m public.album_media%rowtype; obj jsonb;
begin
 if auth.uid() is null or actor is distinct from auth.uid() then raise exception 'Access denied' using errcode='42501';end if;
 select * into m from public.album_media where id=mid for update;
 if not found or m.uploaded_by is distinct from actor or not coalesce(public.can_upload_album_media(m.team_id,m.album_id),false) then raise exception 'Access denied' using errcode='42501';end if;
 if m.media_type<>'photo' or m.file_size is distinct from sz or sz not between 1 and 1048576 or length(ver) not between 1 and 256 or digest !~ '^[0-9a-f]{64}$' or ver is null or digest is null then return false;end if;
 if m.upload_state='ready' then return exists(select 1 from private.album_verified_photo_v3 v where v.media_id=mid and v.object_version=ver and v.byte_size=sz and v.sha256=digest);end if;
 if m.upload_state<>'pending' or m.created_at<now()-interval '24 hours' then return false;end if;
 select metadata into obj from storage.objects where bucket_id='sakura-albums' and name=m.storage_path;
 if not found or obj->>'size' is distinct from sz::text or obj->>'mimetype' is distinct from 'image/jpeg' then return false;end if;
 insert into private.album_verified_photo_v3 values(mid,ver,sz,digest);
 update public.album_media set upload_state='ready' where id=mid;
 return true;
end $$;
create function private.authorized_team_photo_v3(t uuid,al uuid,mid uuid,actor uuid)
returns table(id uuid,team uuid,album uuid,path text,object_version text,byte_size bigint,sha256 text)
language sql stable security definer set search_path='' as $$
 select m.id,m.team_id,m.album_id,m.storage_path,v.object_version,v.byte_size,v.sha256
 from public.album_media m join private.album_verified_photo_v3 v on v.media_id=m.id
 where auth.uid()=actor and m.team_id=t and m.album_id=al and m.id=mid and private.album_photo_visible_v3(t,al,mid)
$$;
revoke all on function private.album_team_active_v3(uuid),private.album_team_scope_v3(uuid,uuid),private.album_photo_visible_v3(uuid,uuid,uuid),private.reserve_team_photo_v3(uuid,uuid,bigint),private.finalize_team_photo_v3(uuid,uuid,text,bigint,text),private.authorized_team_photo_v3(uuid,uuid,uuid,uuid) from public,anon,authenticated;
grant execute on function private.album_team_scope_v3(uuid,uuid),private.album_photo_visible_v3(uuid,uuid,uuid) to authenticated;
commit;
