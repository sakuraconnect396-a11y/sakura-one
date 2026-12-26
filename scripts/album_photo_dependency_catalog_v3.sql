-- Read only, no real rows or secrets. Required subset of actual beta catalog.
with rel as (
 select c.oid,n.nspname||'.'||c.relname as key,c.relrowsecurity,c.relforcerowsecurity
 from pg_class c join pg_namespace n on n.oid=c.relnamespace
 where (n.nspname='public' and c.relname in ('teams','team_members','athletes','parent_links','team_note_images_v1'))
 or (n.nspname='storage' and c.relname in ('objects','buckets'))
 or (n.nspname='auth' and c.relname='sessions')
), cols as (
 select key||'.'||attname as key,format_type(atttypid,atttypmod) as type,attnotnull
 from rel r join pg_attribute a on a.attrelid=r.oid and a.attnum>0 and not a.attisdropped
 where (r.key='public.teams' and attname in ('id','album_storage_limit_bytes'))
 or (r.key='public.team_members' and attname in ('team_id','user_id','role'))
 or (r.key='public.athletes' and attname in ('id','team_id','user_id','status'))
 or (r.key='public.parent_links' and attname in ('team_id','athlete_id','parent_user_id'))
 or (r.key='public.team_note_images_v1' and attname in ('byte_size','quota_released'))
 or (r.key='storage.objects' and attname in ('bucket_id','name','metadata','version'))
 or (r.key='storage.buckets' and attname in ('id','name','public','file_size_limit','allowed_mime_types','versioning_status'))
 or (r.key='auth.sessions' and attname in ('id','user_id','not_after'))
), functions as (
 select n.nspname||'.'||p.proname||'('||oidvectortypes(p.proargtypes)||')' key,
 md5(pg_get_functiondef(p.oid)) digest
 from pg_proc p join pg_namespace n on n.oid=p.pronamespace
 where (n.nspname='private' and p.proname in ('reserve_note_image_v1','note_image_capacity_v1','note_image_session_active_v1'))
 or (n.nspname='public' and p.proname='note_image_edge_rate_v1')
), entries as (
 select 'rel:'||key component,jsonb_build_array(relrowsecurity,relforcerowsecurity) contract from rel
 union all select 'col:'||key,jsonb_build_array(type,attnotnull) from cols
 union all select 'func:'||key,to_jsonb(digest) from functions
 union all select 'policy:'||r.key||'.'||p.polname,jsonb_build_array(p.polcmd,p.polpermissive,pg_get_expr(p.polqual,p.polrelid),pg_get_expr(p.polwithcheck,p.polrelid)) from rel r join pg_policy p on p.polrelid=r.oid where r.key='storage.objects' and p.polname like 'note_image_store_%'
)
select component,contract from entries order by component collate "C"
