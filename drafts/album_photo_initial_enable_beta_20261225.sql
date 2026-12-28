-- Beta ueyiqauadzsghsvwchhj only; no new migration/replay.
begin;
set local search_path=pg_catalog,public;
set local lock_timeout='5s';
set local statement_timeout='60s';
lock table private.album_photo_gate_v3,private.album_photo_albums_v3,private.album_photo_media_v3,private.album_photo_month_v3,private.album_photo_actor_day_v3,storage.buckets,storage.objects in share row exclusive mode;
do $album_guard$ begin
 if (select count(*)::text||':'||md5(coalesce(string_agg(component||':'||md5(contract::text),E'\n' order by component collate "C"),'')) from (-- Read only, no real rows or secrets. Required subset of actual beta catalog.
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
) q) is distinct from '43:fbb8b98d12e9d9db87035a6a8a0a3340' then raise exception 'Album enable-before dependencies mismatch';end if;
 if (select count(*)::text||':'||md5(coalesce(string_agg(component||':'||md5(contract::text),E'\n' order by component collate "C"),'')) from (-- Read only: schema metadata and function digests, effective grants; never reads app rows or returns function bodies.
-- Run with search_path=pg_catalog,public in the SAME transaction on both catalogs.
with rels as (
 select c.*, n.nspname as schema_name, n.nspname||'.'||c.relname as key
 from pg_class c join pg_namespace n on n.oid=c.relnamespace
 where (n.nspname='public' and c.relname in
 ('teams','team_members','athletes','parent_links','competition_records','training_logs','team_invites','team_ranking_visibility_v1','team_ranking_consent_v1'))
 or (n.nspname='private' and c.relname in ('historical_team_visibility_v1','historical_record_consents_v1','historical_record_departure_v1','former_athlete_exit_receipts_v1','former_athlete_exit_corrections_v1','former_athlete_exit_tickets_v1','grow_up_graduation_source_v1','grow_up_graduate_credits_v1'))
), funcs as (
 select p.*, n.nspname as schema_name,
 n.nspname||'.'||p.proname||'('||oidvectortypes(p.proargtypes)||')' as key
 from pg_proc p join pg_namespace n on n.oid=p.pronamespace
 where p.prokind='f' and (
 (n.nspname in ('public','private') and (p.proname ~ '(^ranking_.*_v1$|^historical_.*_v1$|^former_athlete_.*_v1$|^rehearse_former_athlete_.*_v1$|^prepare_former_athlete_.*_v1$|^confirm_former_athlete_.*_v1$|^has_grow_up_graduate_credit_v1$|^create_invite$|^accept_invite$|^revoke_invite$|^get_team_rankings$|^is_team_coach$|^is_team_member$|^diary_guard_113$|^can_manage_attendance$|^reset_ranking_consent_on_membership_change$)'
 or p.oid in (select tgfoid from pg_trigger where tgrelid in (select oid from rels) and not tgisinternal)))
 or (n.nspname='auth' and p.proname='uid'))
), components as (
 select 'provider:auth.jwt' component,jsonb_build_object('definition_md5',md5(pg_get_functiondef('auth.jwt()'::regprocedure)),'owner',pg_get_userbyid((select proowner from pg_proc where oid='auth.jwt()'::regprocedure))) contract
 union all
 select 'provider:auth.sessions',jsonb_build_object('rls',(select relrowsecurity from pg_class where oid='auth.sessions'::regclass),
   'columns',(select jsonb_agg(jsonb_build_array(attname,format_type(atttypid,atttypmod),attnotnull) order by attname) from pg_attribute where attrelid='auth.sessions'::regclass and attname in ('id','user_id','not_after')),
   'select',(select jsonb_object_agg(role,has_table_privilege(role,'auth.sessions','select')) from (values('postgres'),('anon'),('authenticated'),('service_role')) r(role)))
 union all
 select 'function:'||key as component,jsonb_build_object(
  'definition_md5',md5(pg_get_functiondef(oid)),'owner',pg_get_userbyid(proowner),
  'anon_execute',has_function_privilege('anon',oid,'execute'),
  'authenticated_execute',has_function_privilege('authenticated',oid,'execute'),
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
     has_table_privilege(role_name,r.oid,'trigger'))) from (values('anon'),('authenticated')) roles(role_name))
 ) from rels r
 union all
 select 'column:'||r.key||'.'||a.attname,jsonb_build_object('type',format_type(a.atttypid,a.atttypmod),
 'null',not a.attnotnull,'default',pg_get_expr(d.adbin,d.adrelid),'generated',a.attgenerated,'identity',a.attidentity,
 'grants',(select jsonb_object_agg(role_name,jsonb_build_array(
   has_column_privilege(role_name,r.oid,a.attnum,'select'),
   has_column_privilege(role_name,r.oid,a.attnum,'insert'),
   has_column_privilege(role_name,r.oid,a.attnum,'update'),
   has_column_privilege(role_name,r.oid,a.attnum,'references'))) from (values('anon'),('authenticated')) roles(role_name)))
 from rels r join pg_attribute a on a.attrelid=r.oid and a.attnum>0 and not a.attisdropped
 left join pg_attrdef d on d.adrelid=r.oid and d.adnum=a.attnum
 union all
 select 'policy:'||r.key||'.'||p.polname,jsonb_build_object('command',p.polcmd,'permissive',p.polpermissive,
 'roles',(select jsonb_agg(case when x=0 then 'PUBLIC' else pg_get_userbyid(x) end order by case when x=0 then 'PUBLIC' else pg_get_userbyid(x) end) from unnest(p.polroles) x),
 'using',pg_get_expr(p.polqual,p.polrelid),'check',pg_get_expr(p.polwithcheck,p.polrelid))
 from rels r join pg_policy p on p.polrelid=r.oid
 union all
 select 'constraint:'||r.key||'.'||c.conname,jsonb_build_object('definition',pg_get_constraintdef(c.oid,false),'validated',c.convalidated)
 from rels r join pg_constraint c on c.conrelid=r.oid
 union all
 select 'index:'||r.key||'.'||c.relname,jsonb_build_object('definition',pg_get_indexdef(i.indexrelid),
 'valid',i.indisvalid,'ready',i.indisready)
 from rels r join pg_index i on i.indrelid=r.oid join pg_class c on c.oid=i.indexrelid
 union all
 select 'trigger:'||r.key||'.'||t.tgname,jsonb_build_object('definition',pg_get_triggerdef(t.oid,false),'enabled',t.tgenabled)
 from rels r join pg_trigger t on t.tgrelid=r.oid where not t.tgisinternal
 union all
 select 'schema:'||n.nspname,jsonb_build_object('owner',pg_get_userbyid(n.nspowner),
 'anon_usage',has_schema_privilege('anon',n.oid,'usage'),'anon_create',has_schema_privilege('anon',n.oid,'create'),
 'authenticated_usage',has_schema_privilege('authenticated',n.oid,'usage'),'authenticated_create',has_schema_privilege('authenticated',n.oid,'create'))
 from pg_namespace n where n.nspname in ('public','private')
 union all
 select 'role:'||rolname,jsonb_build_object('superuser',rolsuper,'bypass_rls',rolbypassrls,'create_role',rolcreaterole,'inherit',rolinherit)
 from pg_roles where rolname in ('anon','authenticated')
)
select component,contract from components order by component collate "C"
) q) is distinct from '371:30da79c1292ff48991ebb5f1d2350668' then raise exception 'Album enable-before existing mismatch';end if;
 if (select count(*)::text||':'||md5(coalesce(string_agg(component||':'||md5(contract::text),E'\n' order by component collate "C"),'')) from (-- Read only. Scope: every album-v3 relation, column grant, constraint, index,
-- trigger, function body digest/ACL, Storage policy/roles and bucket config.
-- No user records, paths, keys, or actual images are read.
with rels as (
 select c.*,n.nspname||'.'||c.relname key from pg_class c join pg_namespace n on c.relnamespace=n.oid
 where n.nspname in ('public','private') and c.relname like 'album_photo_%_v3' and c.relkind in ('r','p','v','m','f','S')
), fns as (
 select p.*,n.nspname||'.'||p.proname||'('||oidvectortypes(p.proargtypes)||')' key from pg_proc p join pg_namespace n on n.oid=p.pronamespace
 where n.nspname in ('public','private') and p.proname like 'album_photo_%_v3'
), roles as (select role from (values ('anon'),('authenticated'),('service_role')) r(role)),
components as (
 select 'rel:'||r.key component,jsonb_build_object('kind',relkind,'owner',pg_get_userbyid(relowner),'rls',relrowsecurity,'force',relforcerowsecurity,'options',reloptions,
  'acl',coalesce((select jsonb_agg(jsonb_build_array(case when a.grantee=0 then 'PUBLIC' else pg_get_userbyid(a.grantee) end,a.privilege_type,a.is_grantable) order by case when a.grantee=0 then 'PUBLIC' else pg_get_userbyid(a.grantee) end,a.privilege_type,a.is_grantable) from aclexplode(coalesce(relacl,acldefault('r',relowner))) a),'[]'::jsonb),
  'grants',(select jsonb_object_agg(role,jsonb_build_array(has_table_privilege(role,r.oid,'select'),has_table_privilege(role,r.oid,'insert'),has_table_privilege(role,r.oid,'update'),has_table_privilege(role,r.oid,'delete'),has_table_privilege(role,r.oid,'truncate'),has_table_privilege(role,r.oid,'references'),has_table_privilege(role,r.oid,'trigger'))) from roles)
 ) contract from rels r
 union all
 select 'col:'||r.key||'.'||a.attname,jsonb_build_object('type',format_type(a.atttypid,a.atttypmod),'notnull',a.attnotnull,'default',pg_get_expr(d.adbin,d.adrelid),'identity',a.attidentity,'generated',a.attgenerated,
  'grants',(select jsonb_object_agg(role,jsonb_build_array(has_column_privilege(role,r.oid,a.attnum,'select'),has_column_privilege(role,r.oid,a.attnum,'insert'),has_column_privilege(role,r.oid,a.attnum,'update'),has_column_privilege(role,r.oid,a.attnum,'references'))) from roles))
 from rels r join pg_attribute a on a.attrelid=r.oid and a.attnum>0 and not a.attisdropped
 left join pg_attrdef d on d.adrelid=r.oid and d.adnum=a.attnum
 union all
 select 'constraint:'||r.key||'.'||c.conname,jsonb_build_object('definition',pg_get_constraintdef(c.oid,false),'validated',c.convalidated,'deferrable',c.condeferrable,'deferred',c.condeferred) from rels r join pg_constraint c on c.conrelid=r.oid
 union all
 select 'index:'||r.key||'.'||c.relname,jsonb_build_object('definition',pg_get_indexdef(i.indexrelid),'valid',i.indisvalid,'ready',i.indisready,'unique',i.indisunique) from rels r join pg_index i on i.indrelid=r.oid join pg_class c on c.oid=i.indexrelid
 union all
 select 'trigger:'||r.key||'.'||t.tgname,jsonb_build_array(pg_get_triggerdef(t.oid,false),t.tgenabled) from rels r join pg_trigger t on t.tgrelid=r.oid and not t.tgisinternal
 union all
 select 'func:'||p.key,jsonb_build_object('definition_md5',md5(pg_get_functiondef(oid)),'owner',pg_get_userbyid(proowner),'security_definer',prosecdef,'config',proconfig,
  'acl',coalesce((select jsonb_agg(jsonb_build_array(case when a.grantee=0 then 'PUBLIC' else pg_get_userbyid(a.grantee) end,a.privilege_type,a.is_grantable) order by case when a.grantee=0 then 'PUBLIC' else pg_get_userbyid(a.grantee) end,a.privilege_type,a.is_grantable) from aclexplode(coalesce(proacl,acldefault('f',proowner))) a),'[]'::jsonb),
  'execute',(select jsonb_object_agg(role,has_function_privilege(role,p.oid,'execute')) from roles))
 from fns p
 union all
 select 'policy:'||n.nspname||'.'||r.relname||'.'||p.polname,jsonb_build_object('command',p.polcmd,'permissive',p.polpermissive,'roles',(select jsonb_agg(case when x=0 then 'PUBLIC' else pg_get_userbyid(x) end order by case when x=0 then 'PUBLIC' else pg_get_userbyid(x) end) from unnest(p.polroles) x),'using',pg_get_expr(p.polqual,p.polrelid),'check',pg_get_expr(p.polwithcheck,p.polrelid))
 from pg_policy p join pg_class r on r.oid=p.polrelid join pg_namespace n on r.relnamespace=n.oid where r.oid in (select oid from rels) or (n.nspname='storage' and r.relname='objects' and p.polname like 'album_photo_%_v3')
 union all
 select 'bucket:'||id,jsonb_build_array(id,name,public,file_size_limit,allowed_mime_types,versioning_status) from storage.buckets where id='sakura-album-photos-v3'
)
select component,contract from components order by component collate "C"
) q) is distinct from '72:8a55b09e0e00f2150bca3823918b5afe' then raise exception 'Album enable-before album mismatch';end if;
end $album_guard$;

-- Initial activation only; do not re-enable after any previous use with this file.
-- The reviewed actual beta core and fresh backup/restore are separate release gates.
do $album_enable$ begin
 if (select count(*) from private.album_photo_gate_v3)<>1 or
 not exists(select 1 from private.album_photo_gate_v3 where singleton and not enabled) or
 exists(select 1 from private.album_photo_albums_v3) or exists(select 1 from private.album_photo_media_v3) or
 exists(select 1 from private.album_photo_month_v3) or exists(select 1 from private.album_photo_actor_day_v3) or
 exists(select 1 from storage.objects where bucket_id='sakura-album-photos-v3')
 then raise exception 'Album activation is not initial/empty; independent review required';end if;
 update private.album_photo_gate_v3 set enabled=true where singleton and not enabled;
 if not found then raise exception 'Album activation changed concurrently';end if;
end $album_enable$;
do $album_guard$ begin
 if (select count(*)::text||':'||md5(coalesce(string_agg(component||':'||md5(contract::text),E'\n' order by component collate "C"),'')) from (-- Read only, no real rows or secrets. Required subset of actual beta catalog.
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
) q) is distinct from '43:fbb8b98d12e9d9db87035a6a8a0a3340' then raise exception 'Album enable-after dependencies mismatch';end if;
 if (select count(*)::text||':'||md5(coalesce(string_agg(component||':'||md5(contract::text),E'\n' order by component collate "C"),'')) from (-- Read only: schema metadata and function digests, effective grants; never reads app rows or returns function bodies.
-- Run with search_path=pg_catalog,public in the SAME transaction on both catalogs.
with rels as (
 select c.*, n.nspname as schema_name, n.nspname||'.'||c.relname as key
 from pg_class c join pg_namespace n on n.oid=c.relnamespace
 where (n.nspname='public' and c.relname in
 ('teams','team_members','athletes','parent_links','competition_records','training_logs','team_invites','team_ranking_visibility_v1','team_ranking_consent_v1'))
 or (n.nspname='private' and c.relname in ('historical_team_visibility_v1','historical_record_consents_v1','historical_record_departure_v1','former_athlete_exit_receipts_v1','former_athlete_exit_corrections_v1','former_athlete_exit_tickets_v1','grow_up_graduation_source_v1','grow_up_graduate_credits_v1'))
), funcs as (
 select p.*, n.nspname as schema_name,
 n.nspname||'.'||p.proname||'('||oidvectortypes(p.proargtypes)||')' as key
 from pg_proc p join pg_namespace n on n.oid=p.pronamespace
 where p.prokind='f' and (
 (n.nspname in ('public','private') and (p.proname ~ '(^ranking_.*_v1$|^historical_.*_v1$|^former_athlete_.*_v1$|^rehearse_former_athlete_.*_v1$|^prepare_former_athlete_.*_v1$|^confirm_former_athlete_.*_v1$|^has_grow_up_graduate_credit_v1$|^create_invite$|^accept_invite$|^revoke_invite$|^get_team_rankings$|^is_team_coach$|^is_team_member$|^diary_guard_113$|^can_manage_attendance$|^reset_ranking_consent_on_membership_change$)'
 or p.oid in (select tgfoid from pg_trigger where tgrelid in (select oid from rels) and not tgisinternal)))
 or (n.nspname='auth' and p.proname='uid'))
), components as (
 select 'provider:auth.jwt' component,jsonb_build_object('definition_md5',md5(pg_get_functiondef('auth.jwt()'::regprocedure)),'owner',pg_get_userbyid((select proowner from pg_proc where oid='auth.jwt()'::regprocedure))) contract
 union all
 select 'provider:auth.sessions',jsonb_build_object('rls',(select relrowsecurity from pg_class where oid='auth.sessions'::regclass),
   'columns',(select jsonb_agg(jsonb_build_array(attname,format_type(atttypid,atttypmod),attnotnull) order by attname) from pg_attribute where attrelid='auth.sessions'::regclass and attname in ('id','user_id','not_after')),
   'select',(select jsonb_object_agg(role,has_table_privilege(role,'auth.sessions','select')) from (values('postgres'),('anon'),('authenticated'),('service_role')) r(role)))
 union all
 select 'function:'||key as component,jsonb_build_object(
  'definition_md5',md5(pg_get_functiondef(oid)),'owner',pg_get_userbyid(proowner),
  'anon_execute',has_function_privilege('anon',oid,'execute'),
  'authenticated_execute',has_function_privilege('authenticated',oid,'execute'),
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
     has_table_privilege(role_name,r.oid,'trigger'))) from (values('anon'),('authenticated')) roles(role_name))
 ) from rels r
 union all
 select 'column:'||r.key||'.'||a.attname,jsonb_build_object('type',format_type(a.atttypid,a.atttypmod),
 'null',not a.attnotnull,'default',pg_get_expr(d.adbin,d.adrelid),'generated',a.attgenerated,'identity',a.attidentity,
 'grants',(select jsonb_object_agg(role_name,jsonb_build_array(
   has_column_privilege(role_name,r.oid,a.attnum,'select'),
   has_column_privilege(role_name,r.oid,a.attnum,'insert'),
   has_column_privilege(role_name,r.oid,a.attnum,'update'),
   has_column_privilege(role_name,r.oid,a.attnum,'references'))) from (values('anon'),('authenticated')) roles(role_name)))
 from rels r join pg_attribute a on a.attrelid=r.oid and a.attnum>0 and not a.attisdropped
 left join pg_attrdef d on d.adrelid=r.oid and d.adnum=a.attnum
 union all
 select 'policy:'||r.key||'.'||p.polname,jsonb_build_object('command',p.polcmd,'permissive',p.polpermissive,
 'roles',(select jsonb_agg(case when x=0 then 'PUBLIC' else pg_get_userbyid(x) end order by case when x=0 then 'PUBLIC' else pg_get_userbyid(x) end) from unnest(p.polroles) x),
 'using',pg_get_expr(p.polqual,p.polrelid),'check',pg_get_expr(p.polwithcheck,p.polrelid))
 from rels r join pg_policy p on p.polrelid=r.oid
 union all
 select 'constraint:'||r.key||'.'||c.conname,jsonb_build_object('definition',pg_get_constraintdef(c.oid,false),'validated',c.convalidated)
 from rels r join pg_constraint c on c.conrelid=r.oid
 union all
 select 'index:'||r.key||'.'||c.relname,jsonb_build_object('definition',pg_get_indexdef(i.indexrelid),
 'valid',i.indisvalid,'ready',i.indisready)
 from rels r join pg_index i on i.indrelid=r.oid join pg_class c on c.oid=i.indexrelid
 union all
 select 'trigger:'||r.key||'.'||t.tgname,jsonb_build_object('definition',pg_get_triggerdef(t.oid,false),'enabled',t.tgenabled)
 from rels r join pg_trigger t on t.tgrelid=r.oid where not t.tgisinternal
 union all
 select 'schema:'||n.nspname,jsonb_build_object('owner',pg_get_userbyid(n.nspowner),
 'anon_usage',has_schema_privilege('anon',n.oid,'usage'),'anon_create',has_schema_privilege('anon',n.oid,'create'),
 'authenticated_usage',has_schema_privilege('authenticated',n.oid,'usage'),'authenticated_create',has_schema_privilege('authenticated',n.oid,'create'))
 from pg_namespace n where n.nspname in ('public','private')
 union all
 select 'role:'||rolname,jsonb_build_object('superuser',rolsuper,'bypass_rls',rolbypassrls,'create_role',rolcreaterole,'inherit',rolinherit)
 from pg_roles where rolname in ('anon','authenticated')
)
select component,contract from components order by component collate "C"
) q) is distinct from '371:30da79c1292ff48991ebb5f1d2350668' then raise exception 'Album enable-after existing mismatch';end if;
 if (select count(*)::text||':'||md5(coalesce(string_agg(component||':'||md5(contract::text),E'\n' order by component collate "C"),'')) from (-- Read only. Scope: every album-v3 relation, column grant, constraint, index,
-- trigger, function body digest/ACL, Storage policy/roles and bucket config.
-- No user records, paths, keys, or actual images are read.
with rels as (
 select c.*,n.nspname||'.'||c.relname key from pg_class c join pg_namespace n on c.relnamespace=n.oid
 where n.nspname in ('public','private') and c.relname like 'album_photo_%_v3' and c.relkind in ('r','p','v','m','f','S')
), fns as (
 select p.*,n.nspname||'.'||p.proname||'('||oidvectortypes(p.proargtypes)||')' key from pg_proc p join pg_namespace n on n.oid=p.pronamespace
 where n.nspname in ('public','private') and p.proname like 'album_photo_%_v3'
), roles as (select role from (values ('anon'),('authenticated'),('service_role')) r(role)),
components as (
 select 'rel:'||r.key component,jsonb_build_object('kind',relkind,'owner',pg_get_userbyid(relowner),'rls',relrowsecurity,'force',relforcerowsecurity,'options',reloptions,
  'acl',coalesce((select jsonb_agg(jsonb_build_array(case when a.grantee=0 then 'PUBLIC' else pg_get_userbyid(a.grantee) end,a.privilege_type,a.is_grantable) order by case when a.grantee=0 then 'PUBLIC' else pg_get_userbyid(a.grantee) end,a.privilege_type,a.is_grantable) from aclexplode(coalesce(relacl,acldefault('r',relowner))) a),'[]'::jsonb),
  'grants',(select jsonb_object_agg(role,jsonb_build_array(has_table_privilege(role,r.oid,'select'),has_table_privilege(role,r.oid,'insert'),has_table_privilege(role,r.oid,'update'),has_table_privilege(role,r.oid,'delete'),has_table_privilege(role,r.oid,'truncate'),has_table_privilege(role,r.oid,'references'),has_table_privilege(role,r.oid,'trigger'))) from roles)
 ) contract from rels r
 union all
 select 'col:'||r.key||'.'||a.attname,jsonb_build_object('type',format_type(a.atttypid,a.atttypmod),'notnull',a.attnotnull,'default',pg_get_expr(d.adbin,d.adrelid),'identity',a.attidentity,'generated',a.attgenerated,
  'grants',(select jsonb_object_agg(role,jsonb_build_array(has_column_privilege(role,r.oid,a.attnum,'select'),has_column_privilege(role,r.oid,a.attnum,'insert'),has_column_privilege(role,r.oid,a.attnum,'update'),has_column_privilege(role,r.oid,a.attnum,'references'))) from roles))
 from rels r join pg_attribute a on a.attrelid=r.oid and a.attnum>0 and not a.attisdropped
 left join pg_attrdef d on d.adrelid=r.oid and d.adnum=a.attnum
 union all
 select 'constraint:'||r.key||'.'||c.conname,jsonb_build_object('definition',pg_get_constraintdef(c.oid,false),'validated',c.convalidated,'deferrable',c.condeferrable,'deferred',c.condeferred) from rels r join pg_constraint c on c.conrelid=r.oid
 union all
 select 'index:'||r.key||'.'||c.relname,jsonb_build_object('definition',pg_get_indexdef(i.indexrelid),'valid',i.indisvalid,'ready',i.indisready,'unique',i.indisunique) from rels r join pg_index i on i.indrelid=r.oid join pg_class c on c.oid=i.indexrelid
 union all
 select 'trigger:'||r.key||'.'||t.tgname,jsonb_build_array(pg_get_triggerdef(t.oid,false),t.tgenabled) from rels r join pg_trigger t on t.tgrelid=r.oid and not t.tgisinternal
 union all
 select 'func:'||p.key,jsonb_build_object('definition_md5',md5(pg_get_functiondef(oid)),'owner',pg_get_userbyid(proowner),'security_definer',prosecdef,'config',proconfig,
  'acl',coalesce((select jsonb_agg(jsonb_build_array(case when a.grantee=0 then 'PUBLIC' else pg_get_userbyid(a.grantee) end,a.privilege_type,a.is_grantable) order by case when a.grantee=0 then 'PUBLIC' else pg_get_userbyid(a.grantee) end,a.privilege_type,a.is_grantable) from aclexplode(coalesce(proacl,acldefault('f',proowner))) a),'[]'::jsonb),
  'execute',(select jsonb_object_agg(role,has_function_privilege(role,p.oid,'execute')) from roles))
 from fns p
 union all
 select 'policy:'||n.nspname||'.'||r.relname||'.'||p.polname,jsonb_build_object('command',p.polcmd,'permissive',p.polpermissive,'roles',(select jsonb_agg(case when x=0 then 'PUBLIC' else pg_get_userbyid(x) end order by case when x=0 then 'PUBLIC' else pg_get_userbyid(x) end) from unnest(p.polroles) x),'using',pg_get_expr(p.polqual,p.polrelid),'check',pg_get_expr(p.polwithcheck,p.polrelid))
 from pg_policy p join pg_class r on r.oid=p.polrelid join pg_namespace n on r.relnamespace=n.oid where r.oid in (select oid from rels) or (n.nspname='storage' and r.relname='objects' and p.polname like 'album_photo_%_v3')
 union all
 select 'bucket:'||id,jsonb_build_array(id,name,public,file_size_limit,allowed_mime_types,versioning_status) from storage.buckets where id='sakura-album-photos-v3'
)
select component,contract from components order by component collate "C"
) q) is distinct from '72:8a55b09e0e00f2150bca3823918b5afe' then raise exception 'Album enable-after album mismatch';end if;
end $album_guard$;
do $album_gate_check$ begin
 if not exists(select 1 from private.album_photo_gate_v3 where singleton and enabled is true) then raise exception 'Album final gate mismatch';end if;
 if has_function_privilege('anon','public.album_photo_dispatch_v3(text,uuid,uuid,uuid,uuid,jsonb)','execute') or
 has_function_privilege('authenticated','public.album_photo_dispatch_v3(text,uuid,uuid,uuid,uuid,jsonb)','execute') or
 not has_function_privilege('service_role','public.album_photo_dispatch_v3(text,uuid,uuid,uuid,uuid,jsonb)','execute')
 then raise exception 'Album dispatch ACL drift';end if;
end $album_gate_check$;
-- Even enabled, no session/actor/team is authorized by the gate alone.
set local role service_role;
do $album_gate_sentinel$ begin
 begin perform public.album_photo_dispatch_v3('ready','00000000-0000-0000-0000-000000000000',null,'00000000-0000-0000-0000-000000000000',null,'{}');
 raise exception 'Sessionless album accepted';exception when insufficient_privilege then null;end;
end $album_gate_sentinel$;
reset role;
commit;
