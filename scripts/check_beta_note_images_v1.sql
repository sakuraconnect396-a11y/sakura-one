-- Read-only catalog preflight for authorized isolated Storage rehearsal.
-- Never print real notes, image metadata, user IDs or secrets.
select table_schema,table_name,column_name,data_type,is_nullable
from information_schema.columns
where (table_schema='storage' and table_name in ('buckets','objects'))
 or (table_schema='public' and table_name in ('team_notes_052','team_note_images_v1'))
order by table_schema,table_name,ordinal_position;
select schemaname,tablename,policyname,permissive,roles,cmd,qual,with_check
from pg_policies
where (schemaname='storage' and tablename='objects')
 or (schemaname='public' and tablename in ('team_notes_052','team_note_images_v1'))
order by schemaname,tablename,policyname;
select c.relname,c.relrowsecurity,c.relforcerowsecurity
from pg_class c join pg_namespace n on n.oid=c.relnamespace
where (n.nspname='storage' and c.relname='objects')
 or (n.nspname='public' and c.relname in ('team_notes_052','team_note_images_v1'));
select n.nspname,p.proname,p.prosecdef,p.proconfig,p.proacl
from pg_proc p join pg_namespace n on n.oid=p.pronamespace
where p.proname in ('team_note_audience_ready_v1','reserve_note_image_v1','finalize_note_image_v1','note_image_object_v1','begin_note_image_upload_v1','withdraw_note_image_v1','expire_note_image_reservations_v1','note_image_capacity_v1','note_image_storage_metadata_v1','note_image_session_active_v1');
select id,public,file_size_limit,allowed_mime_types
from storage.buckets where id='sakura-note-images-v1';
-- Structural checks for candidate image server; live Auth/Storage operations
-- and exact policy predicates still need independent isolated verification.
with worker as (select (select oid from pg_roles where rolname='sakura_note_image_worker_v1') as oid),
required(signature) as (values
 ('private.reserve_note_image_v1(uuid,uuid,uuid,integer,integer)'),
 ('private.begin_note_image_upload_v1(uuid,uuid)'),
 ('private.finalize_note_image_v1(uuid,uuid,text,text)'),
 ('private.withdraw_note_image_v1(uuid,uuid,uuid,integer,uuid)'),
 ('private.note_image_capacity_v1(uuid,uuid,uuid)'),
 ('private.note_image_object_v1(uuid,uuid,uuid)'),
 ('private.note_image_storage_metadata_v1(text)'),
 ('private.note_image_session_active_v1(uuid,uuid)')
), funcs as (
 select r.signature as check_name,
 case when p.oid is null or worker.oid is null then 'missing'
 when not p.prosecdef or not coalesce(p.proconfig @> array['search_path=""'],false) then 'contract'
 when has_function_privilege('anon',p.oid,'execute') or has_function_privilege('authenticated',p.oid,'execute') then 'client_execute'
 when not has_function_privilege(worker.oid,p.oid,'execute') then 'worker_execute_missing'
 else 'ok' end result
 from required r cross join worker left join pg_proc p on p.oid=to_regprocedure(r.signature)
), columns as (
 select wanted.n as check_name,
 case when a.attnum is null or not a.atttypid=any(wanted.types) then 'missing_or_type' else 'ok' end result
 from (values
 ('auth.sessions.id','auth.sessions','id',array['uuid'::regtype]),
 ('auth.sessions.user_id','auth.sessions','user_id',array['uuid'::regtype]),
 ('storage.objects.version','storage.objects','version',array['text'::regtype,'uuid'::regtype]),
 ('storage.objects.metadata','storage.objects','metadata',array['jsonb'::regtype]),
 ('team_note_images_v1.content_sha256','public.team_note_images_v1','content_sha256',array['text'::regtype])
 ) wanted(n,rel,col,types)
 left join pg_attribute a on a.attrelid=to_regclass(wanted.rel) and a.attname=wanted.col and not a.attisdropped
), permissions as (
 select 'worker role' as check_name,
 case when exists(select 1 from pg_roles r where r.oid=worker.oid and not r.rolcanlogin and not r.rolsuper and not r.rolbypassrls) then 'ok' else 'missing_or_unsafe' end result from worker
 union all
 select 'worker direct-table access',
 case when worker.oid is null then 'missing'
 when exists(select 1 from pg_class c where c.oid in (to_regclass('public.team_note_images_v1'),to_regclass('storage.objects'),to_regclass('auth.sessions')) and
  (has_table_privilege(worker.oid,c.oid,'SELECT, INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER') or has_any_column_privilege(worker.oid,c.oid,'SELECT, INSERT, UPDATE, REFERENCES'))) then 'direct_access' else 'ok' end from worker
 union all
 select 'worker maintenance access',
 case when worker.oid is null or to_regprocedure('private.expire_note_image_reservations_v1(integer)') is null then 'missing'
 when has_function_privilege(worker.oid,to_regprocedure('private.expire_note_image_reservations_v1(integer)'),'execute') then 'unsafe' else 'ok' end from worker
 union all
 select 'client digest access',
 case when a.attnum is null then 'missing'
 when has_column_privilege('authenticated',a.attrelid,a.attnum,'SELECT') or has_column_privilege('anon',a.attrelid,a.attnum,'SELECT') then 'unsafe' else 'ok' end
 from (select 1) x left join pg_attribute a on a.attrelid=to_regclass('public.team_note_images_v1') and a.attname='content_sha256' and not a.attisdropped
)
select * from funcs union all select * from columns union all select * from permissions order by check_name;
