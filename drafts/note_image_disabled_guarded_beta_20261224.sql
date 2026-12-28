-- Beta116 exact reduced provider contract + full candidate schema. Initially OFF.
begin;
set local search_path=pg_catalog,public;
set local standard_conforming_strings=on;
set local lock_timeout='5s';
set local statement_timeout='60s';
lock table public.teams,public.team_members,public.athletes,public.parent_links,public.team_notes_052,storage.buckets,storage.objects,auth.sessions in share row exclusive mode;
do $image_guard$ begin
 if (select count(*)::text||':'||md5(string_agg(component||':'||md5(contract::text),E'\n' order by component collate "C")) from (-- Read only: schema metadata and function digests, effective grants; never reads app rows or returns function bodies.
-- Run with search_path=pg_catalog,public in the SAME transaction on both catalogs.
with rels as (
 select c.*, n.nspname as schema_name, n.nspname||'.'||c.relname as key
 from pg_class c join pg_namespace n on n.oid=c.relnamespace
 where (n.nspname='public' and c.relname in
 ('teams','team_members','athletes','parent_links','team_notes_052','team_note_images_v1'))
 or (n.nspname='private' and c.relname in ('note_image_edge_gate_v1','note_image_edge_month_v1','note_image_edge_actor_day_v1'))
 or (n.nspname='storage' and c.relname in ('buckets','objects')) or (n.nspname='auth' and c.relname='sessions')
), funcs as (
 select p.*, n.nspname as schema_name,
 n.nspname||'.'||p.proname||'('||oidvectortypes(p.proargtypes)||')' as key
 from pg_proc p join pg_namespace n on n.oid=p.pronamespace
 where p.prokind='f' and (
 (n.nspname in ('public','private') and (p.proname ~ '(^note_image_.*_v1$|^reserve_note_image_v1$|^begin_note_image_upload_v1$|^finalize_note_image_v1$|^withdraw_note_image_v1$|^expire_note_image_reservations_v1$|^team_note_audience_ready_v1$|^bump_team_note_revision_052$|^recheck_team_note_coach_052$|^is_team_coach$|^is_team_member$)'
 or p.oid in (select tgfoid from pg_trigger where tgrelid in (select oid from rels where schema_name in ('public','private')) and not tgisinternal)))
 or (n.nspname='auth' and p.proname='uid'))
), components as (
 select 'function:'||key as component,jsonb_build_object(
  'definition_md5',md5(pg_get_functiondef(oid)),'owner',pg_get_userbyid(proowner),
  'anon_execute',has_function_privilege('anon',oid,'execute'),
  'authenticated_execute',has_function_privilege('authenticated',oid,'execute'),'service_execute',has_function_privilege('service_role',oid,'execute'),'image_worker_execute',case when exists(select from pg_roles where rolname='sakura_note_image_worker_v1') then has_function_privilege('sakura_note_image_worker_v1',oid,'execute') else null end,
  'public_execute',exists(select from aclexplode(coalesce(proacl,acldefault('f',proowner))) a where grantee=0 and privilege_type='EXECUTE'),
  'acl',coalesce((select jsonb_agg(jsonb_build_array(case when a.grantee=0 then 'PUBLIC' else pg_get_userbyid(a.grantee) end,a.privilege_type,a.is_grantable) order by case when a.grantee=0 then 'PUBLIC' else pg_get_userbyid(a.grantee) end,a.privilege_type,a.is_grantable) from aclexplode(coalesce(proacl,acldefault('f',proowner))) a),'[]'::jsonb)
 ) as contract from funcs
 union all
 select 'relation:'||key,jsonb_build_object('kind',relkind,'owner',pg_get_userbyid(relowner),
  'rls',relrowsecurity,'force_rls',relforcerowsecurity,'options',reloptions,
  'definition',case when relkind in ('v','m') then pg_get_viewdef(oid,false) end,
  'grants',(select jsonb_object_agg(role_name,jsonb_build_array(
     has_table_privilege(role_name,r.oid,'select'),has_table_privilege(role_name,r.oid,'insert'),
     has_table_privilege(role_name,r.oid,'update'),has_table_privilege(role_name,r.oid,'delete'),
     has_table_privilege(role_name,r.oid,'truncate'),has_table_privilege(role_name,r.oid,'references'),
     has_table_privilege(role_name,r.oid,'trigger'))) from (values('anon'),('authenticated'),('service_role')) roles(role_name))
 ) from rels r
 union all
 select 'column:'||r.key||'.'||a.attname,jsonb_build_object('type',format_type(a.atttypid,a.atttypmod),
 'null',not a.attnotnull,'default',pg_get_expr(d.adbin,d.adrelid),'generated',a.attgenerated,'identity',a.attidentity,
 'grants',(select jsonb_object_agg(role_name,jsonb_build_array(
   has_column_privilege(role_name,r.oid,a.attnum,'select'),
   has_column_privilege(role_name,r.oid,a.attnum,'insert'),
   has_column_privilege(role_name,r.oid,a.attnum,'update'),
   has_column_privilege(role_name,r.oid,a.attnum,'references'))) from (values('anon'),('authenticated'),('service_role')) roles(role_name)))
 from rels r join pg_attribute a on a.attrelid=r.oid and a.attnum>0 and not a.attisdropped
 left join pg_attrdef d on d.adrelid=r.oid and d.adnum=a.attnum
 where r.schema_name in ('public','private') or (r.key='storage.buckets' and a.attname in ('id','name','public','file_size_limit','allowed_mime_types')) or (r.key='storage.objects' and a.attname in ('id','bucket_id','name','version','metadata')) or (r.key='auth.sessions' and a.attname in ('id','user_id'))
 union all
 select 'policy:'||r.key||'.'||p.polname,jsonb_build_object('command',p.polcmd,'permissive',p.polpermissive,
 'roles',(select jsonb_agg(case when x=0 then 'PUBLIC' else pg_get_userbyid(x) end order by case when x=0 then 'PUBLIC' else pg_get_userbyid(x) end) from unnest(p.polroles) x),
 'using',pg_get_expr(p.polqual,p.polrelid),'check',pg_get_expr(p.polwithcheck,p.polrelid))
 from rels r join pg_policy p on p.polrelid=r.oid
 union all
 select 'constraint:'||r.key||'.'||c.conname,jsonb_build_object('definition',pg_get_constraintdef(c.oid,false),'validated',c.convalidated)
 from rels r join pg_constraint c on c.conrelid=r.oid where r.schema_name in ('public','private')
 union all
 select 'index:'||r.key||'.'||c.relname,jsonb_build_object('definition',pg_get_indexdef(i.indexrelid),
 'valid',i.indisvalid,'ready',i.indisready)
 from rels r join pg_index i on i.indrelid=r.oid join pg_class c on c.oid=i.indexrelid where r.schema_name in ('public','private')
 union all
 select 'trigger:'||r.key||'.'||t.tgname,jsonb_build_object('definition',pg_get_triggerdef(t.oid,false),'enabled',t.tgenabled)
 from rels r join pg_trigger t on t.tgrelid=r.oid where not t.tgisinternal and r.schema_name in ('public','private')
 union all
 select 'schema:'||n.nspname,jsonb_build_object('owner',pg_get_userbyid(n.nspowner),
 'anon_usage',has_schema_privilege('anon',n.oid,'usage'),'anon_create',has_schema_privilege('anon',n.oid,'create'),
 'authenticated_usage',has_schema_privilege('authenticated',n.oid,'usage'),'authenticated_create',has_schema_privilege('authenticated',n.oid,'create'))
 from pg_namespace n where n.nspname in ('public','private')
 union all
 select 'role:'||rolname,jsonb_build_object('superuser',rolsuper,'bypass_rls',rolbypassrls,'create_role',rolcreaterole,'inherit',rolinherit)
 from pg_roles where rolname in ('anon','authenticated','service_role','sakura_note_image_worker_v1')
)
select component,contract from components order by component collate "C") s) is distinct from '121:598d462c240bf13c9e101df9731d946b' then raise exception 'Note image catalog mismatch: before';end if;
end $image_guard$;

do $image_pre$ begin
 if exists(select from storage.buckets) or exists(select from storage.objects) then raise exception 'Existing storage requires new review';end if;
end $image_pre$;
-- Candidate only. Requires team_note_audience_v1 and a trusted image service.
-- No client upload, signed URL, public bucket, or API activation here.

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

-- Additive candidate, requires the independently guarded team_note_images_v1.
-- The only public-facing RPCs are service_role-only, with an initially OFF gate.

create table private.note_image_edge_gate_v1(singleton boolean primary key check(singleton),enabled boolean not null default false);
insert into private.note_image_edge_gate_v1(singleton) values(true);
alter table private.note_image_edge_gate_v1 enable row level security;
revoke all on private.note_image_edge_gate_v1 from public,anon,authenticated,service_role;
grant select on private.note_image_edge_gate_v1 to service_role;
create table private.note_image_edge_month_v1(
 month_start date primary key, requests integer not null default 0 check(requests>=0),
 uploads integer not null default 0 check(uploads>=0), downloads integer not null default 0 check(downloads>=0));
create table private.note_image_edge_actor_day_v1(
 actor uuid not null, day date not null, requests integer not null default 0 check(requests>=0),
 uploads integer not null default 0 check(uploads>=0), downloads integer not null default 0 check(downloads>=0),
 primary key(actor,day));
alter table private.note_image_edge_month_v1 enable row level security;
alter table private.note_image_edge_actor_day_v1 enable row level security;
revoke all on private.note_image_edge_month_v1,private.note_image_edge_actor_day_v1 from public,anon,authenticated,service_role;
grant select,insert,update on private.note_image_edge_month_v1,private.note_image_edge_actor_day_v1 to service_role;
-- Rate is shared across Edge instances and charged before any image work.
-- Counts are intentionally conservative (including failed requests); user IDs
-- never leave the server. No storage cleanup or data erasure here.
create function public.note_image_edge_rate_v1(p_actor uuid,p_action text) returns boolean
language plpgsql security invoker set search_path='' as $$
declare d date:=(now() at time zone 'UTC')::date; m date:=date_trunc('month',now() at time zone 'UTC')::date;
 a private.note_image_edge_actor_day_v1%rowtype; g private.note_image_edge_month_v1%rowtype;
 up integer:=case when p_action='upload' then 1 else 0 end;
 down integer:=case when p_action='download' then 1 else 0 end;
begin
 if current_user<>'service_role' or p_actor is null or p_action is null or p_action not in ('ready','list','capacity','upload','withdraw','download') then return false;end if;
 if not coalesce((select enabled from private.note_image_edge_gate_v1 where singleton),false) then return false;end if;
 if not exists(select 1 from public.team_members where user_id=p_actor and role in ('coach','athlete','parent')) then return false;end if;
 perform pg_catalog.pg_advisory_xact_lock(741852,3);
 insert into private.note_image_edge_month_v1(month_start) values(m) on conflict do nothing;
 select * into g from private.note_image_edge_month_v1 where month_start=m for update;
 if g.requests>=5000 or g.uploads+up>100 or g.downloads+down>500 then return false;end if;
 insert into private.note_image_edge_actor_day_v1(actor,day) values(p_actor,d) on conflict do nothing;
 select * into a from private.note_image_edge_actor_day_v1 where actor=p_actor and day=d for update;
 if a.requests>=120 or a.uploads+up>10 or a.downloads+down>60 then return false;end if;
 update private.note_image_edge_month_v1 set requests=requests+1,uploads=uploads+up,downloads=downloads+down where month_start=m;
 update private.note_image_edge_actor_day_v1 set requests=requests+1,uploads=uploads+up,downloads=downloads+down where actor=p_actor and day=d;
 return true;
end $$;
revoke all on function public.note_image_edge_rate_v1(uuid,text) from public,anon,authenticated;
grant execute on function public.note_image_edge_rate_v1(uuid,text) to service_role;
-- Fixed shapes map the existing server adapter's private statements. This
-- entry is never granted to the browser, never executes dynamic SQL, and
-- refuses all operations including private object metadata when OFF.
create function public.note_image_edge_dispatch_v1(p_op text,p_args jsonb) returns jsonb
language plpgsql security invoker set search_path='' as $$
declare expected integer; result jsonb; extra bigint;
begin
 if current_user<>'service_role' or not coalesce((select enabled from private.note_image_edge_gate_v1 where singleton),false) then raise exception 'Image service unavailable' using errcode='42501';end if;
 expected:=case p_op when 'session' then 2 when 'reserve' then 5 when 'begin' then 2 when 'finalize' then 4 when 'withdraw' then 5 when 'capacity' then 3 when 'object' then 3 when 'metadata' then 1 else null end;
 if expected is null or p_args is null or jsonb_typeof(p_args)<>'array' or jsonb_array_length(p_args)<>expected or octet_length(p_args::text)>2048 then raise exception 'Invalid operation' using errcode='22023';end if;
 case p_op
 when 'session' then result:=jsonb_build_array(jsonb_build_object('result',private.note_image_session_active_v1((p_args->>0)::uuid,(p_args->>1)::uuid)));
 when 'reserve' then
  -- Retain headroom for other buckets and stop on unknown object sizes.
  if exists(select 1 from storage.objects where bucket_id<>'sakura-note-images-v1' and coalesce(metadata->>'size','') !~ '^[0-9]{1,12}$') then raise exception 'Storage capacity unknown' using errcode='23514';end if;
  select coalesce(sum((metadata->>'size')::bigint),0) into extra from storage.objects where bucket_id<>'sakura-note-images-v1';
  if extra>104857600 then raise exception 'Storage capacity exceeded' using errcode='23514';end if;
  result:=jsonb_build_array(jsonb_build_object('result',private.reserve_note_image_v1((p_args->>0)::uuid,(p_args->>1)::uuid,(p_args->>2)::uuid,(p_args->>3)::integer,(p_args->>4)::integer)));
 when 'begin' then result:=jsonb_build_array(jsonb_build_object('result',private.begin_note_image_upload_v1((p_args->>0)::uuid,(p_args->>1)::uuid)));
 when 'finalize' then result:=jsonb_build_array(jsonb_build_object('result',private.finalize_note_image_v1((p_args->>0)::uuid,(p_args->>1)::uuid,p_args->>2,p_args->>3)));
 when 'withdraw' then result:=jsonb_build_array(jsonb_build_object('result',private.withdraw_note_image_v1((p_args->>0)::uuid,(p_args->>1)::uuid,(p_args->>2)::uuid,(p_args->>3)::integer,(p_args->>4)::uuid)));
 when 'capacity' then result:=jsonb_build_array(jsonb_build_object('result',private.note_image_capacity_v1((p_args->>0)::uuid,(p_args->>1)::uuid,(p_args->>2)::uuid)));
 when 'object' then select coalesce(jsonb_agg(to_jsonb(r)),'[]'::jsonb) into result from private.note_image_object_v1((p_args->>0)::uuid,(p_args->>1)::uuid,(p_args->>2)::uuid) r;
 when 'metadata' then select coalesce(jsonb_agg(to_jsonb(r)),'[]'::jsonb) into result from private.note_image_storage_metadata_v1(p_args->>0) r;
 end case;
 return result;
end $$;
revoke all on function public.note_image_edge_dispatch_v1(text,jsonb) from public,anon,authenticated;
grant execute on function public.note_image_edge_dispatch_v1(text,jsonb) to service_role;

do $image_guard$ begin
 if (select count(*)::text||':'||md5(string_agg(component||':'||md5(contract::text),E'\n' order by component collate "C")) from (-- Read only: schema metadata and function digests, effective grants; never reads app rows or returns function bodies.
-- Run with search_path=pg_catalog,public in the SAME transaction on both catalogs.
with rels as (
 select c.*, n.nspname as schema_name, n.nspname||'.'||c.relname as key
 from pg_class c join pg_namespace n on n.oid=c.relnamespace
 where (n.nspname='public' and c.relname in
 ('teams','team_members','athletes','parent_links','team_notes_052','team_note_images_v1'))
 or (n.nspname='private' and c.relname in ('note_image_edge_gate_v1','note_image_edge_month_v1','note_image_edge_actor_day_v1'))
 or (n.nspname='storage' and c.relname in ('buckets','objects')) or (n.nspname='auth' and c.relname='sessions')
), funcs as (
 select p.*, n.nspname as schema_name,
 n.nspname||'.'||p.proname||'('||oidvectortypes(p.proargtypes)||')' as key
 from pg_proc p join pg_namespace n on n.oid=p.pronamespace
 where p.prokind='f' and (
 (n.nspname in ('public','private') and (p.proname ~ '(^note_image_.*_v1$|^reserve_note_image_v1$|^begin_note_image_upload_v1$|^finalize_note_image_v1$|^withdraw_note_image_v1$|^expire_note_image_reservations_v1$|^team_note_audience_ready_v1$|^bump_team_note_revision_052$|^recheck_team_note_coach_052$|^is_team_coach$|^is_team_member$)'
 or p.oid in (select tgfoid from pg_trigger where tgrelid in (select oid from rels where schema_name in ('public','private')) and not tgisinternal)))
 or (n.nspname='auth' and p.proname='uid'))
), components as (
 select 'function:'||key as component,jsonb_build_object(
  'definition_md5',md5(pg_get_functiondef(oid)),'owner',pg_get_userbyid(proowner),
  'anon_execute',has_function_privilege('anon',oid,'execute'),
  'authenticated_execute',has_function_privilege('authenticated',oid,'execute'),'service_execute',has_function_privilege('service_role',oid,'execute'),'image_worker_execute',case when exists(select from pg_roles where rolname='sakura_note_image_worker_v1') then has_function_privilege('sakura_note_image_worker_v1',oid,'execute') else null end,
  'public_execute',exists(select from aclexplode(coalesce(proacl,acldefault('f',proowner))) a where grantee=0 and privilege_type='EXECUTE'),
  'acl',coalesce((select jsonb_agg(jsonb_build_array(case when a.grantee=0 then 'PUBLIC' else pg_get_userbyid(a.grantee) end,a.privilege_type,a.is_grantable) order by case when a.grantee=0 then 'PUBLIC' else pg_get_userbyid(a.grantee) end,a.privilege_type,a.is_grantable) from aclexplode(coalesce(proacl,acldefault('f',proowner))) a),'[]'::jsonb)
 ) as contract from funcs
 union all
 select 'relation:'||key,jsonb_build_object('kind',relkind,'owner',pg_get_userbyid(relowner),
  'rls',relrowsecurity,'force_rls',relforcerowsecurity,'options',reloptions,
  'definition',case when relkind in ('v','m') then pg_get_viewdef(oid,false) end,
  'grants',(select jsonb_object_agg(role_name,jsonb_build_array(
     has_table_privilege(role_name,r.oid,'select'),has_table_privilege(role_name,r.oid,'insert'),
     has_table_privilege(role_name,r.oid,'update'),has_table_privilege(role_name,r.oid,'delete'),
     has_table_privilege(role_name,r.oid,'truncate'),has_table_privilege(role_name,r.oid,'references'),
     has_table_privilege(role_name,r.oid,'trigger'))) from (values('anon'),('authenticated'),('service_role')) roles(role_name))
 ) from rels r
 union all
 select 'column:'||r.key||'.'||a.attname,jsonb_build_object('type',format_type(a.atttypid,a.atttypmod),
 'null',not a.attnotnull,'default',pg_get_expr(d.adbin,d.adrelid),'generated',a.attgenerated,'identity',a.attidentity,
 'grants',(select jsonb_object_agg(role_name,jsonb_build_array(
   has_column_privilege(role_name,r.oid,a.attnum,'select'),
   has_column_privilege(role_name,r.oid,a.attnum,'insert'),
   has_column_privilege(role_name,r.oid,a.attnum,'update'),
   has_column_privilege(role_name,r.oid,a.attnum,'references'))) from (values('anon'),('authenticated'),('service_role')) roles(role_name)))
 from rels r join pg_attribute a on a.attrelid=r.oid and a.attnum>0 and not a.attisdropped
 left join pg_attrdef d on d.adrelid=r.oid and d.adnum=a.attnum
 where r.schema_name in ('public','private') or (r.key='storage.buckets' and a.attname in ('id','name','public','file_size_limit','allowed_mime_types')) or (r.key='storage.objects' and a.attname in ('id','bucket_id','name','version','metadata')) or (r.key='auth.sessions' and a.attname in ('id','user_id'))
 union all
 select 'policy:'||r.key||'.'||p.polname,jsonb_build_object('command',p.polcmd,'permissive',p.polpermissive,
 'roles',(select jsonb_agg(case when x=0 then 'PUBLIC' else pg_get_userbyid(x) end order by case when x=0 then 'PUBLIC' else pg_get_userbyid(x) end) from unnest(p.polroles) x),
 'using',pg_get_expr(p.polqual,p.polrelid),'check',pg_get_expr(p.polwithcheck,p.polrelid))
 from rels r join pg_policy p on p.polrelid=r.oid
 union all
 select 'constraint:'||r.key||'.'||c.conname,jsonb_build_object('definition',pg_get_constraintdef(c.oid,false),'validated',c.convalidated)
 from rels r join pg_constraint c on c.conrelid=r.oid where r.schema_name in ('public','private')
 union all
 select 'index:'||r.key||'.'||c.relname,jsonb_build_object('definition',pg_get_indexdef(i.indexrelid),
 'valid',i.indisvalid,'ready',i.indisready)
 from rels r join pg_index i on i.indrelid=r.oid join pg_class c on c.oid=i.indexrelid where r.schema_name in ('public','private')
 union all
 select 'trigger:'||r.key||'.'||t.tgname,jsonb_build_object('definition',pg_get_triggerdef(t.oid,false),'enabled',t.tgenabled)
 from rels r join pg_trigger t on t.tgrelid=r.oid where not t.tgisinternal and r.schema_name in ('public','private')
 union all
 select 'schema:'||n.nspname,jsonb_build_object('owner',pg_get_userbyid(n.nspowner),
 'anon_usage',has_schema_privilege('anon',n.oid,'usage'),'anon_create',has_schema_privilege('anon',n.oid,'create'),
 'authenticated_usage',has_schema_privilege('authenticated',n.oid,'usage'),'authenticated_create',has_schema_privilege('authenticated',n.oid,'create'))
 from pg_namespace n where n.nspname in ('public','private')
 union all
 select 'role:'||rolname,jsonb_build_object('superuser',rolsuper,'bypass_rls',rolbypassrls,'create_role',rolcreaterole,'inherit',rolinherit)
 from pg_roles where rolname in ('anon','authenticated','service_role','sakura_note_image_worker_v1')
)
select component,contract from components order by component collate "C") s) is distinct from '194:0b486c9f0008e081d9f9a56f2790fec0' then raise exception 'Note image catalog mismatch: after';end if;
end $image_guard$;

do $image_post$ begin
 if not exists(select 1 from storage.buckets where id='sakura-note-images-v1' and name=id and public is false and file_size_limit=1048576 and allowed_mime_types=array['image/jpeg']::text[]) or (select count(*) from storage.buckets)<>1 or exists(select from storage.objects) or exists(select from public.team_note_images_v1) or exists(select from private.note_image_edge_gate_v1 where enabled) then raise exception 'Image bucket or gate mismatch';end if;
end $image_post$;

set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000000',true);
select set_config('request.jwt.claims','{"sub":"00000000-0000-0000-0000-000000000000","role":"authenticated"}',true);
do $image_auth$ begin
 if current_user<>'authenticated' or auth.uid() is distinct from '00000000-0000-0000-0000-000000000000'::uuid or not row_security_active('public.team_note_images_v1'::regclass) or not row_security_active('storage.objects'::regclass) then raise exception 'Image RLS inactive';end if;
 if exists(select id from public.team_note_images_v1) or exists(select 1 from storage.objects where bucket_id='sakura-note-images-v1') then raise exception 'Unrelated actor can read';end if;
 begin perform public.note_image_edge_dispatch_v1('metadata','[]');raise exception 'User RPC accepted';exception when insufficient_privilege then null;end;
 begin perform public.note_image_edge_rate_v1('00000000-0000-0000-0000-000000000000','ready');raise exception 'User rate accepted';exception when insufficient_privilege then null;end;
 begin perform content_sha256 from public.team_note_images_v1 limit 1;raise exception 'User digest accepted';exception when insufficient_privilege then null;end;
end $image_auth$;
reset role;
set local role anon;
select set_config('request.jwt.claim.sub','',true);
select set_config('request.jwt.claims','{"role":"anon"}',true);
do $image_anon$ begin
 if auth.uid() is not null or not row_security_active('storage.objects'::regclass) then raise exception 'Anonymous RLS inactive';end if;
 if exists(select 1 from storage.objects where bucket_id='sakura-note-images-v1') then raise exception 'Anonymous object accepted';end if;
 begin perform id from public.team_note_images_v1 limit 1;raise exception 'Anonymous image accepted';exception when insufficient_privilege then null;end;
 begin perform public.note_image_edge_dispatch_v1('metadata','[]');raise exception 'Anonymous RPC accepted';exception when insufficient_privilege then null;end;
end $image_anon$;
reset role;
set local role service_role;
do $image_off$ begin
 if public.note_image_edge_rate_v1('00000000-0000-0000-0000-000000000000','ready') then raise exception 'Disabled rate accepted';end if;
 begin perform public.note_image_edge_dispatch_v1('session','["00000000-0000-0000-0000-000000000000","00000000-0000-0000-0000-000000000000"]');raise exception 'Disabled image service accepted';exception when insufficient_privilege then null;end;
end $image_off$;
reset role;
commit;
