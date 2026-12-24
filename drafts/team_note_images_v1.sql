-- Candidate only. Requires team_note_audience_v1 and a trusted image service.
-- No client upload, signed URL, public bucket, or API activation here.
begin;
do $$ begin
 if not public.team_note_audience_ready_v1() then raise exception 'Note audience guard required'; end if;
 if not exists(select 1 from pg_catalog.pg_class where oid='storage.objects'::regclass and relrowsecurity) then
  raise exception 'Storage RLS required';
 end if;
 if exists(select 1 from storage.buckets where id='sakura-note-images-v1') then
  raise exception 'Existing bucket requires review';
 end if;
end $$;
create schema if not exists private;
insert into storage.buckets(id,name,public,file_size_limit,allowed_mime_types)
 values('sakura-note-images-v1','sakura-note-images-v1',false,1048576,array['image/jpeg']);
-- Even a separate permissive policy cannot permit browser reads, writes, or
-- signed URLs. A trusted download endpoint must check the user's note access.
create policy note_image_store_read_guard_v1 on storage.objects as restrictive for select to public
using(bucket_id<>'sakura-note-images-v1');
create policy note_image_store_insert_guard_v1 on storage.objects as restrictive for insert to public
with check(bucket_id<>'sakura-note-images-v1');
create policy note_image_store_update_guard_v1 on storage.objects as restrictive for update to public
using(bucket_id<>'sakura-note-images-v1') with check(bucket_id<>'sakura-note-images-v1');
create policy note_image_store_delete_guard_v1 on storage.objects as restrictive for delete to public
using(bucket_id<>'sakura-note-images-v1');
create table public.team_note_images_v1(
 id uuid primary key default gen_random_uuid(),
 team_id uuid not null references public.teams(id),
 note_id uuid not null references public.team_notes_052(id),
 uploader uuid not null,
 note_revision integer not null check(note_revision>0),
 byte_size integer not null check(byte_size between 1 and 1048576),
 state text not null default 'pending' check(state in ('pending','ready','withdrawn','expired')),
 storage_path text generated always as (team_id::text||'/'||note_id::text||'/'||id::text||'.jpg') stored,
 object_version text,
 content_sha256 text check(content_sha256 is null or content_sha256 ~ '^[0-9a-f]{64}$'),
 upload_started_at timestamptz,
 quota_released boolean not null default false,
 withdrawn_at timestamptz,
 withdrawn_by uuid,
 created_at timestamptz not null default now(),
 check(state<>'ready' or (object_version is not null and content_sha256 is not null and upload_started_at is not null)),
 check(not quota_released or (state='expired' and upload_started_at is null and object_version is null)),
 check(state<>'withdrawn' or (withdrawn_at is not null and withdrawn_by is not null))
);
create index note_images_scope_v1 on public.team_note_images_v1(team_id,note_id,state);
alter table public.team_note_images_v1 enable row level security;
revoke all on public.team_note_images_v1 from public,anon,authenticated;
grant select(id,team_id,note_id,byte_size,created_at) on public.team_note_images_v1 to authenticated;
create policy note_image_read_guard_v1 on public.team_note_images_v1 as restrictive for select to public
using(state='ready' and exists(select 1 from public.team_notes_052 n
 where n.id=note_id and n.team_id=team_note_images_v1.team_id and not n.archived));
create policy note_image_read_v1 on public.team_note_images_v1 for select to authenticated using(true);
-- Actor is resolved by the trusted server from verified user authentication;
-- never accept actor from client JSON. All pending and withdrawn bytes count
-- until verified cleanup; no release via an untrusted request.
create function private.reserve_note_image_v1(p_actor uuid,p_team uuid,p_note uuid,p_revision integer,p_size integer)
returns jsonb language plpgsql security definer set search_path='' as $$
declare n public.team_notes_052%rowtype; m public.team_note_images_v1%rowtype;
 total_bytes bigint; team_bytes bigint; note_count bigint;
begin
 if p_actor is null or p_size is null or p_size not between 1 and 1048576 then raise exception 'Invalid image'; end if;
 perform pg_catalog.pg_advisory_xact_lock(741852,2);
 select * into n from public.team_notes_052 where id=p_note and team_id=p_team for update;
 if not found or n.archived or n.revision is distinct from p_revision or not exists(
 select 1 from public.team_members where team_id=p_team and user_id=p_actor and role='coach')
 then raise exception 'Access denied or changed note' using errcode='42501'; end if;
 select coalesce(sum(byte_size) filter(where not quota_released),0),coalesce(sum(byte_size) filter(where team_id=p_team and not quota_released),0),
 count(*) filter(where note_id=p_note and state in ('pending','ready'))
 into total_bytes,team_bytes,note_count from public.team_note_images_v1;
 if total_bytes+p_size>104857600 or team_bytes+p_size>26214400 or note_count>=3
 then raise exception 'Note image quota exceeded' using errcode='23514'; end if;
 insert into public.team_note_images_v1(team_id,note_id,uploader,note_revision,byte_size)
 values(p_team,p_note,p_actor,p_revision,p_size) returning * into m;
 return jsonb_build_object('id',m.id,'path',m.storage_path,'size',m.byte_size);
end $$;
-- The trusted server must obtain this one-time claim before any Storage put.
-- If the claim response is lost, do not put and do not retry it.
create function private.begin_note_image_upload_v1(p_actor uuid,p_id uuid)
returns boolean language plpgsql security definer set search_path='' as $$
declare m public.team_note_images_v1%rowtype; n public.team_notes_052%rowtype;
begin
 select * into m from public.team_note_images_v1 where id=p_id for update;
 if not found or p_actor is null or m.uploader is distinct from p_actor
  or m.state<>'pending' or m.upload_started_at is not null
  or m.created_at<=now()-interval '1 hour' then return false; end if;
 select * into n from public.team_notes_052 where id=m.note_id and team_id=m.team_id for update;
 if not found or n.archived or n.revision<>m.note_revision or not exists(
 select 1 from public.team_members where team_id=m.team_id and user_id=p_actor and role='coach') then return false; end if;
 update public.team_note_images_v1 set upload_started_at=clock_timestamp() where id=p_id;
 return true;
end $$;
create function private.finalize_note_image_v1(p_actor uuid,p_id uuid,p_version text,p_sha256 text)
returns boolean language plpgsql security definer set search_path='' as $$
declare m public.team_note_images_v1%rowtype; n public.team_notes_052%rowtype; obj jsonb; v text;
begin
 if p_actor is null or p_version is null or p_version='' or p_sha256 is null or p_sha256 !~ '^[0-9a-f]{64}$' then return false; end if;
 select * into m from public.team_note_images_v1 where id=p_id for update;
 if not found or m.uploader is distinct from p_actor or m.state<>'pending' or m.upload_started_at is null or m.created_at<=now()-interval '1 hour' then return false; end if;
 select * into n from public.team_notes_052 where id=m.note_id and team_id=m.team_id for update;
 if not found or n.archived or n.revision<>m.note_revision or not exists(
 select 1 from public.team_members where team_id=m.team_id and user_id=p_actor and role='coach') then return false; end if;
 select metadata,version into obj,v from storage.objects where bucket_id='sakura-note-images-v1' and name=m.storage_path;
 if not found or v is distinct from p_version or obj->>'mimetype' is distinct from 'image/jpeg'
 or coalesce(obj->>'size','') !~ '^[0-9]{1,7}$' then return false; end if;
 if (obj->>'size')::integer<>m.byte_size then return false; end if;
 update public.team_note_images_v1 set state='ready',object_version=p_version,content_sha256=p_sha256 where id=p_id;
 return true;
end $$;
-- Withdrawal changes visibility only. Keep the bytes/audit record. A stale
-- coach, note revision, or mismatched note/team must not withdraw anything.
create function private.withdraw_note_image_v1(p_actor uuid,p_team uuid,p_note uuid,p_revision integer,p_id uuid)
returns boolean language plpgsql security definer set search_path='' as $$
declare m public.team_note_images_v1%rowtype; n public.team_notes_052%rowtype;
begin
 select * into m from public.team_note_images_v1 where id=p_id and team_id=p_team and note_id=p_note for update;
 if not found or p_actor is null or m.state not in ('ready','withdrawn') then return false; end if;
 select * into n from public.team_notes_052 where id=m.note_id and team_id=m.team_id for update;
 if not found or n.archived or n.revision is distinct from p_revision or not exists(
 select 1 from public.team_members where team_id=p_team and user_id=p_actor and role='coach') then return false; end if;
 if m.state='withdrawn' then return true; end if;
 update public.team_note_images_v1 set state='withdrawn',withdrawn_at=clock_timestamp(),withdrawn_by=p_actor where id=p_id;
 return true;
end $$;
-- Bounded maintenance of expired pending reservations. A never-claimed
-- reservation can be released only when Storage has no object. A claimed
-- reservation could still have an in-flight PUT, so preserve its quota even
-- if no object is visible. No physical Storage deletes and no ready/withdrawn
-- rows are changed. Never reuse a path. Run only from trusted server.
create function private.expire_note_image_reservations_v1(p_limit integer default 100)
returns jsonb language plpgsql security definer set search_path='' as $$
declare m public.team_note_images_v1%rowtype; unused boolean; expired_count integer:=0; released_count integer:=0;
begin
 if p_limit is null or p_limit not between 1 and 100 then raise exception 'Invalid maintenance limit'; end if;
 perform pg_catalog.pg_advisory_xact_lock(741852,2);
 for m in select * from public.team_note_images_v1
  where state='pending' and created_at<=now()-interval '1 hour'
  order by created_at,id limit p_limit for update skip locked
 loop
  unused:=m.upload_started_at is null and m.object_version is null and not exists(
    select 1 from storage.objects where bucket_id='sakura-note-images-v1' and name=m.storage_path);
  update public.team_note_images_v1 set state='expired',quota_released=unused where id=m.id;
  expired_count:=expired_count+1;
  if unused then released_count:=released_count+1; end if;
 end loop;
 return jsonb_build_object('expired',expired_count,'released',released_count);
end $$;
-- No other team's usage disclosed: only team totals and effective free bytes
-- within both provisional ceilings, and this note's pending/ready count.
create function private.note_image_capacity_v1(p_actor uuid,p_team uuid,p_note uuid)
returns jsonb language plpgsql stable security definer set search_path='' as $$
declare team_bytes bigint; total_bytes bigint; note_count bigint; holds bigint;
begin
 if p_actor is null or not exists(select 1 from public.team_members where team_id=p_team and user_id=p_actor and role='coach')
 or not exists(select 1 from public.team_notes_052 where id=p_note and team_id=p_team and not archived)
 then raise exception 'Access denied' using errcode='42501'; end if;
 select coalesce(sum(byte_size) filter(where not quota_released and team_id=p_team),0),
 coalesce(sum(byte_size) filter(where not quota_released),0),
 count(*) filter(where note_id=p_note and state in ('pending','ready')),
 count(*) filter(where team_id=p_team and state='expired' and not quota_released)
 into team_bytes,total_bytes,note_count,holds from public.team_note_images_v1;
 return jsonb_build_object('remaining',greatest(0,least(26214400-team_bytes,104857600-total_bytes)),
 'slots',greatest(0,3-note_count),'expiredHeld',holds);
end $$;
-- Privileged download uses this exact identity only AFTER an invoker query
-- in the requesting user's context returns the same note image. No signed URL.
-- The endpoint must recheck user access after downloading the immutable bytes.
create function private.note_image_object_v1(p_id uuid,p_team uuid,p_note uuid)
returns table(storage_path text,object_version text,byte_size integer,content_sha256 text)
language sql stable security definer set search_path='' as $$
 select m.storage_path,m.object_version,m.byte_size,m.content_sha256 from public.team_note_images_v1 m
 where m.id=p_id and m.team_id=p_team and m.note_id=p_note and m.state='ready'
$$;
-- Restricted server metadata lookup; refuse unknown paths, unclaimed reservations,
-- withdrawn/expired objects and inconsistent metadata. The actual Storage schema
-- (including version semantics) must be verified before using this candidate.
create function private.note_image_storage_metadata_v1(p_path text)
returns table(object_version text,byte_size integer,mimetype text)
language sql stable security definer set search_path='' as $$
 select o.version::text,case when coalesce(o.metadata->>'size','') ~ '^[0-9]{1,7}$'
  then (o.metadata->>'size')::integer else null end,o.metadata->>'mimetype'
 from public.team_note_images_v1 m join storage.objects o on o.name=m.storage_path
 where m.storage_path=p_path and o.bucket_id='sakura-note-images-v1'
 and m.state in ('pending','ready') and m.upload_started_at is not null
 and (m.state='pending' or o.version::text=m.object_version)
$$;
-- A verified JWT's session_id must still belong to the Auth user. This uses
-- the current auth.sessions catalog; absence or schema mismatch fails closed.
create function private.note_image_session_active_v1(p_actor uuid,p_session uuid)
returns boolean language sql stable security definer set search_path='' as $$
 select exists(select 1 from auth.sessions s where s.id=p_session and s.user_id=p_actor)
$$;
revoke all on function private.reserve_note_image_v1(uuid,uuid,uuid,integer,integer),
 private.begin_note_image_upload_v1(uuid,uuid),private.finalize_note_image_v1(uuid,uuid,text,text),
 private.withdraw_note_image_v1(uuid,uuid,uuid,integer,uuid),private.expire_note_image_reservations_v1(integer),
 private.note_image_capacity_v1(uuid,uuid,uuid),private.note_image_object_v1(uuid,uuid,uuid),
 private.note_image_storage_metadata_v1(text),private.note_image_session_active_v1(uuid,uuid)
 from public,anon,authenticated;
grant usage on schema private to service_role;
grant execute on function private.reserve_note_image_v1(uuid,uuid,uuid,integer,integer),
 private.begin_note_image_upload_v1(uuid,uuid),private.finalize_note_image_v1(uuid,uuid,text,text),
 private.withdraw_note_image_v1(uuid,uuid,uuid,integer,uuid),private.expire_note_image_reservations_v1(integer),
 private.note_image_capacity_v1(uuid,uuid,uuid),private.note_image_object_v1(uuid,uuid,uuid),
 private.note_image_storage_metadata_v1(text),private.note_image_session_active_v1(uuid,uuid)
 to service_role;
-- Dedicated worker role, distinct from broad Storage service key. Connect
-- only through an operator-provisioned trusted server connection whose
-- current_user is this NOLOGIN role; the API never creates credentials.
create role sakura_note_image_worker_v1 nologin;
grant usage on schema private to sakura_note_image_worker_v1;
grant execute on function private.reserve_note_image_v1(uuid,uuid,uuid,integer,integer),
 private.begin_note_image_upload_v1(uuid,uuid),private.finalize_note_image_v1(uuid,uuid,text,text),
 private.withdraw_note_image_v1(uuid,uuid,uuid,integer,uuid),private.note_image_capacity_v1(uuid,uuid,uuid),
 private.note_image_object_v1(uuid,uuid,uuid),private.note_image_storage_metadata_v1(text),
 private.note_image_session_active_v1(uuid,uuid) to sakura_note_image_worker_v1;
commit;
