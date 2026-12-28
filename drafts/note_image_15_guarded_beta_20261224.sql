begin;
set local search_path=pg_catalog,public;
set local lock_timeout='5s';
set local statement_timeout='30s';
lock table private.note_image_edge_gate_v1,public.team_note_images_v1,public.team_notes_052,public.team_members,storage.buckets,storage.objects in share row exclusive mode;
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
select component,contract from components order by component collate "C") s) is distinct from '194:0b486c9f0008e081d9f9a56f2790fec0' then raise exception 'Note image catalog mismatch: before';end if;
end $image_guard$;

do $image_pre$ begin
 if not exists(select 1 from private.note_image_edge_gate_v1 where singleton and enabled) then raise exception 'Image gate not enabled'; end if;
 if exists(select 1 from public.team_members where user_id='00000000-0000-0000-0000-000000000000'::uuid) then raise exception 'Synthetic actor collision';end if;
end $image_pre$;
create or replace function private.reserve_note_image_v1(p_actor uuid,p_team uuid,p_note uuid,p_revision integer,p_size integer)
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
 if total_bytes+p_size>104857600 or team_bytes+p_size>26214400 or note_count>=15
 then raise exception 'Note image quota exceeded' using errcode='23514'; end if;
 insert into public.team_note_images_v1(team_id,note_id,uploader,note_revision,byte_size)
 values(p_team,p_note,p_actor,p_revision,p_size) returning * into m;
 return jsonb_build_object('id',m.id,'path',m.storage_path,'size',m.byte_size);
end $$;
create or replace function private.note_image_capacity_v1(p_actor uuid,p_team uuid,p_note uuid)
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
 'slots',greatest(0,15-note_count),'expiredHeld',holds);
end $$;
create or replace function public.note_image_edge_rate_v1(p_actor uuid,p_action text) returns boolean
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
 if a.requests>=120 or a.uploads+up>20 or a.downloads+down>60 then return false;end if;
 update private.note_image_edge_month_v1 set requests=requests+1,uploads=uploads+up,downloads=downloads+down where month_start=m;
 update private.note_image_edge_actor_day_v1 set requests=requests+1,uploads=uploads+up,downloads=downloads+down where actor=p_actor and day=d;
 return true;
end $$;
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
select component,contract from components order by component collate "C") s) is distinct from '194:2a3050dda23200140739368d8243180e' then raise exception 'Note image catalog mismatch: after';end if;
end $image_guard$;

set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000000',true);
select set_config('request.jwt.claims','{"sub":"00000000-0000-0000-0000-000000000000","role":"authenticated"}',true);
do $image_auth$ begin
 if current_user<>'authenticated' or auth.uid() is distinct from '00000000-0000-0000-0000-000000000000'::uuid or not row_security_active('public.team_note_images_v1'::regclass) or not row_security_active('storage.objects'::regclass) then raise exception 'Image RLS inactive';end if;
 if exists(select id from public.team_note_images_v1) or exists(select 1 from storage.objects where bucket_id='sakura-note-images-v1') then raise exception 'Unrelated actor can read';end if;
 begin perform public.note_image_edge_dispatch_v1('metadata','[]');raise exception 'User RPC accepted';exception when insufficient_privilege then null;end;
 begin perform public.note_image_edge_rate_v1('00000000-0000-0000-0000-000000000000','ready');raise exception 'User rate accepted';exception when insufficient_privilege then null;end;
end $image_auth$;
reset role;
set local role service_role;
do $probe$ declare z uuid:='00000000-0000-0000-0000-000000000000';begin
 if public.note_image_edge_rate_v1(z,'upload') then raise exception 'Nonmember rate accepted';end if;
 begin perform public.note_image_edge_dispatch_v1('capacity',jsonb_build_array(z,z,z));raise exception 'Nonmember capacity accepted';exception when insufficient_privilege then null;end;
end $probe$;
reset role;
commit;
