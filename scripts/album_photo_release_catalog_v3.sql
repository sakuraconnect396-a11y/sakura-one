-- Read only. Scope: every album-v3 relation, column grant, constraint, index,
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
select component,contract from components order by component collate "C";
