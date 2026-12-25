-- Beta project ueyiqauadzsghsvwchhj ONLY. New private album v3, initially OFF.
-- Do not use on production, do not retry if guard mismatches.
begin;
set local search_path=pg_catalog,public;
set local standard_conforming_strings=on;
set local lock_timeout='5s';
set local statement_timeout='60s';
lock table public.teams,public.team_members,public.athletes,public.parent_links,public.team_note_images_v1,auth.sessions,storage.buckets,storage.objects in share row exclusive mode;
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
) q) is distinct from '43:fbb8b98d12e9d9db87035a6a8a0a3340' then raise exception 'Album before dependencies mismatch';end if;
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
) q) is distinct from '371:30da79c1292ff48991ebb5f1d2350668' then raise exception 'Album before existing mismatch';end if;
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
) q) is distinct from '0:d41d8cd98f00b204e9800998ecf8427e' then raise exception 'Album before album mismatch';end if;
end $album_guard$;
do $album_pre$ begin
 if to_regclass('public.team_albums') is not null or to_regclass('public.album_media') is not null or
    (select count(*) from storage.buckets)<>1 or not exists(select 1 from storage.buckets where id='sakura-note-images-v1') or
    exists(select 1 from storage.objects where bucket_id='sakura-album-photos-v3')
 then raise exception 'Existing album or unexpected bucket requires review';end if;
end $album_pre$;
insert into storage.buckets(id,name,public,file_size_limit,allowed_mime_types,versioning_status)
values('sakura-album-photos-v3','sakura-album-photos-v3',false,1048576,array['image/jpeg'],'DISABLED');
create policy album_photo_store_read_guard_v3 on storage.objects as restrictive for select to public using(bucket_id<>'sakura-album-photos-v3');
create policy album_photo_store_insert_guard_v3 on storage.objects as restrictive for insert to public with check(bucket_id<>'sakura-album-photos-v3');
create policy album_photo_store_update_guard_v3 on storage.objects as restrictive for update to public using(bucket_id<>'sakura-album-photos-v3') with check(bucket_id<>'sakura-album-photos-v3');
create policy album_photo_store_delete_guard_v3 on storage.objects as restrictive for delete to public using(bucket_id<>'sakura-album-photos-v3');
create table private.album_photo_gate_v3(singleton boolean primary key default true check(singleton),enabled boolean not null default false);
insert into private.album_photo_gate_v3 default values;
create table private.album_photo_albums_v3(
 team_id uuid not null references public.teams(id),id uuid not null default gen_random_uuid(),
 title text not null check(length(btrim(title)) between 1 and 80),
 created_by uuid not null,request_id uuid not null,created_at timestamptz not null default now(),
 primary key(team_id,id),unique(team_id,created_by,request_id)
);
create table private.album_photo_media_v3(
 id uuid primary key default gen_random_uuid(),team_id uuid not null,album_id uuid not null,
 uploader uuid not null,request_id uuid not null,created_at timestamptz not null default now(),
 byte_size integer not null check(byte_size between 1 and 1048576),
 content_sha256 text not null check(content_sha256 ~ '^[0-9a-f]{64}$'),
 storage_path text generated always as(team_id::text||'/'||album_id::text||'/'||id::text||'.jpg') stored,
 state text not null default 'pending' check(state in ('pending','ready','withdrawn','expired')),
 upload_started_at timestamptz,object_version text,withdrawn_at timestamptz,withdrawn_by uuid,
 quota_released boolean not null default false,
 unique(team_id,album_id,uploader,request_id),unique(storage_path),
 foreign key(team_id,album_id) references private.album_photo_albums_v3(team_id,id),
 check(state<>'ready' or (object_version is not null and upload_started_at is not null)),
 check(state<>'withdrawn' or (withdrawn_at is not null and withdrawn_by is not null and object_version is not null)),
 check(not quota_released or ((state='expired' and upload_started_at is null and object_version is null) or state='withdrawn'))
);
create index album_photo_page_v3 on private.album_photo_media_v3(team_id,album_id,created_at desc,id desc) where state='ready';
create table private.album_photo_month_v3(month_start date primary key,requests integer not null default 0,uploads integer not null default 0,downloads integer not null default 0);
create table private.album_photo_actor_day_v3(actor uuid not null,day date not null,requests integer not null default 0,uploads integer not null default 0,downloads integer not null default 0,primary key(actor,day));
alter table private.album_photo_gate_v3 enable row level security;
alter table private.album_photo_albums_v3 enable row level security;
alter table private.album_photo_media_v3 enable row level security;
alter table private.album_photo_month_v3 enable row level security;
alter table private.album_photo_actor_day_v3 enable row level security;
revoke all on private.album_photo_gate_v3,private.album_photo_albums_v3,private.album_photo_media_v3,private.album_photo_month_v3,private.album_photo_actor_day_v3 from public,anon,authenticated,service_role;
create function private.album_photo_scope_v3(actor uuid,sess uuid,t uuid,write_access boolean)
returns boolean language sql stable security definer set search_path='' as $$
 select exists(select 1 from private.album_photo_gate_v3 where singleton and enabled)
 and exists(select 1 from storage.buckets b where b.id='sakura-album-photos-v3' and b.public is false and b.versioning_status='DISABLED' and b.file_size_limit=1048576 and b.allowed_mime_types=array['image/jpeg'])
 and actor is not null and sess is not null and t is not null
 and exists(select 1 from auth.sessions s where s.user_id=actor and s.id=sess and (s.not_after is null or s.not_after>now()))
 and exists(select 1 from public.team_members m where m.team_id=t and m.user_id=actor and (
 m.role='coach' or (write_access is false and (
 (m.role='athlete' and exists(select 1 from public.athletes a where a.team_id=t and a.user_id=actor and a.status='active'))
 or (m.role='parent' and exists(select 1 from public.parent_links l join public.athletes a on a.id=l.athlete_id and a.team_id=l.team_id where l.team_id=t and l.parent_user_id=actor and a.status='active'))
 ))))
$$;
create function private.album_photo_rate_v3(actor uuid,sess uuid,t uuid,action text)
returns boolean language plpgsql security definer set search_path='' as $$
declare m date:=date_trunc('month',now() at time zone 'UTC')::date;d date:=(now() at time zone 'UTC')::date; up int;down int;g private.album_photo_month_v3%rowtype;a private.album_photo_actor_day_v3%rowtype;
begin
 if action is null or action not in ('albums','list','download','create','upload','remove','capacity') or not private.album_photo_scope_v3(actor,sess,t,action in ('create','upload','remove','capacity')) then return false;end if;
 up:=case when action='upload' then 1 else 0 end;down:=case when action='download' then 1 else 0 end;
 perform pg_catalog.pg_advisory_xact_lock(741852,7);
 if not private.album_photo_scope_v3(actor,sess,t,action in ('create','upload','remove','capacity')) then return false;end if;
 insert into private.album_photo_month_v3(month_start) values(m) on conflict do nothing;
 select * into g from private.album_photo_month_v3 where month_start=m for update;
 if g.requests>=3000 or g.uploads+up>100 or g.downloads+down>500 then return false;end if;
 insert into private.album_photo_actor_day_v3(actor,day) values(actor,d) on conflict do nothing;
 select * into a from private.album_photo_actor_day_v3 x where x.actor=album_photo_rate_v3.actor and x.day=d for update;
 if a.requests>=120 or a.uploads+up>20 or a.downloads+down>60 then return false;end if;
 update private.album_photo_month_v3 set requests=requests+1,uploads=uploads+up,downloads=downloads+down where month_start=m;
 update private.album_photo_actor_day_v3 x set requests=requests+1,uploads=uploads+up,downloads=downloads+down where x.actor=album_photo_rate_v3.actor and x.day=d;
 return true;
end $$;
-- Scope is deliberately team-wide. No target-person tags, no location-group
-- publication or external sharing. All fields in get/list are safe for UI.
create function public.album_photo_dispatch_v3(op text,actor uuid,sess uuid,t uuid,al uuid,args jsonb)
returns jsonb language plpgsql security definer set search_path='' as $$
declare m private.album_photo_media_v3%rowtype; a private.album_photo_albums_v3%rowtype;
 rid uuid;mid uuid;sz int;sha text;ver text;title text;before_ts timestamptz;before_id uuid;
 obj jsonb;v text;object_count bigint;g bigint;tb bigint;out_rows jsonb;last_row jsonb;
begin
 if op is null or args is null or jsonb_typeof(args)<>'object' or length(args::text)>4096
 or op not in ('ready','rate','albums','create','list','capacity','reserve','begin','finalize','object','upload_metadata','delete_probe','withdraw','release','expire')
 then raise exception 'Unavailable' using errcode='42501';end if;
 if not private.album_photo_scope_v3(actor,sess,t,op in ('create','capacity','reserve','begin','finalize','upload_metadata','delete_probe','withdraw','release','expire')) then raise exception 'Unavailable' using errcode='42501';end if;
 if op='ready' then
  return jsonb_build_object('available',true,'canManage',private.album_photo_scope_v3(actor,sess,t,true));
 elsif op='rate' then
  return to_jsonb(private.album_photo_rate_v3(actor,sess,t,args->>'action'));
 elsif op='albums' then
  select coalesce(jsonb_agg(to_jsonb(x) order by x.created_at desc,x.id desc),'[]') into out_rows from
   (select ar.id,ar.team_id,ar.title,ar.created_at from private.album_photo_albums_v3 ar where ar.team_id=t order by ar.created_at desc,ar.id desc limit 50) x;
  return out_rows;
 elsif op='create' then
  title:=btrim(args->>'title');rid:=(args->>'requestId')::uuid;
  if title is null or length(title) not between 1 and 80 or rid is null then raise exception 'Invalid album';end if;
  perform pg_catalog.pg_advisory_xact_lock(741852,6);
  if not private.album_photo_scope_v3(actor,sess,t,true) then raise exception 'Unavailable' using errcode='42501';end if;
  select * into a from private.album_photo_albums_v3 x where x.team_id=t and x.created_by=actor and x.request_id=rid;
  if found then if a.title is distinct from title then raise exception 'Request changed';end if;
  else
   if (select count(*) from private.album_photo_albums_v3 where team_id=t)>=50 then raise exception 'Album limit';end if;
   insert into private.album_photo_albums_v3(team_id,title,created_by,request_id) values(t,title,actor,rid) returning * into a;
  end if;
  return jsonb_build_object('id',a.id,'team_id',a.team_id,'title',a.title,'created_at',a.created_at);
 end if;
 if not exists(select 1 from private.album_photo_albums_v3 x where x.team_id=t and x.id=al) then raise exception 'Unavailable' using errcode='42501';end if;
 if op='list' then
  before_ts:=(args->>'beforeTime')::timestamptz;before_id:=(args->>'beforeId')::uuid;
  if (before_ts is null)<>(before_id is null) or (before_ts is not null and not isfinite(before_ts)) then raise exception 'Invalid cursor';end if;
  select coalesce(jsonb_agg(to_jsonb(x) order by x.created_at desc,x.id desc),'[]') into out_rows from
   (select id,team_id,album_id,'photo'::text media_type,byte_size file_size,created_at from private.album_photo_media_v3
    where team_id=t and album_id=al and state='ready' and (before_ts is null or (created_at,id)<(before_ts,before_id))
    order by created_at desc,id desc limit 6) x;
  if jsonb_array_length(out_rows)>5 then last_row:=out_rows->4;out_rows:=out_rows-5;else last_row:=null;end if;
  return jsonb_build_object('rows',out_rows,'next',case when last_row is null then null else jsonb_build_object('time',last_row->>'created_at','id',last_row->>'id') end);
 elsif op in ('capacity','reserve') then
  -- Existing notes have a separate fixed 100 MiB global ceiling; this album
  -- adds at most 100 MiB global and 25 MiB or the configured team cap.
  if op='reserve' then
   rid:=(args->>'requestId')::uuid;sz:=(args->>'size')::int;sha:=args->>'sha256';
   if rid is null or sz is null or sz not between 1 and 1048576 or sha is null or sha !~ '^[0-9a-f]{64}$' then raise exception 'Invalid photo';end if;
  end if;
  perform pg_catalog.pg_advisory_xact_lock(741852,6);
  if not private.album_photo_scope_v3(actor,sess,t,true) then raise exception 'Unavailable' using errcode='42501';end if;
  select coalesce(sum(byte_size) filter(where not quota_released),0),coalesce(sum(byte_size) filter(where not quota_released and team_id=t),0)
    into g,tb from private.album_photo_media_v3;
  tb:=greatest(0,least(26214400,(select album_storage_limit_bytes from public.teams where id=t))-tb);
  g:=greatest(0,104857600-g);
  if op='capacity' then return jsonb_build_object('remaining',least(g,tb));end if;
  select * into m from private.album_photo_media_v3 x where x.team_id=t and x.album_id=al and x.uploader=actor and x.request_id=rid;
  if found then
   if m.byte_size<>sz or m.content_sha256<>sha then raise exception 'Request changed';end if;
   return jsonb_build_object('id',m.id,'state',m.state,'new',false);
  end if;
  if sz>least(g,tb) then raise exception 'Album quota exceeded' using errcode='23514';end if;
  insert into private.album_photo_media_v3(team_id,album_id,uploader,request_id,byte_size,content_sha256) values(t,al,actor,rid,sz,sha) returning * into m;
  return jsonb_build_object('id',m.id,'state',m.state,'new',true);
 elsif op='expire' then
  -- Only unclaimed reservations can release quota; claimed ones may have
  -- in-flight puts. No physical deletion of storage.objects rows.
  perform pg_catalog.pg_advisory_xact_lock(741852,6);
  if not private.album_photo_scope_v3(actor,sess,t,true) then raise exception 'Unavailable' using errcode='42501';end if;
  with picked as (select id from private.album_photo_media_v3 where team_id=t and album_id=al and state='pending' and created_at<now()-interval '1 hour' order by created_at,id limit 100 for update skip locked)
  update private.album_photo_media_v3 m2 set state='expired',quota_released=m2.upload_started_at is null and not exists(select 1 from storage.objects o where o.bucket_id='sakura-album-photos-v3' and o.name=m2.storage_path) where m2.id in(select id from picked);
  return to_jsonb(true);
 end if;
 mid:=(args->>'id')::uuid;
 select * into m from private.album_photo_media_v3 x where x.id=mid and x.team_id=t and x.album_id=al for update;
 if not found or not private.album_photo_scope_v3(actor,sess,t,op in ('begin','finalize','upload_metadata','delete_probe','withdraw','release')) then raise exception 'Unavailable' using errcode='42501';end if;
 if op='begin' then
  if m.uploader<>actor or m.state<>'pending' or m.upload_started_at is not null or m.created_at<=now()-interval '1 hour' then return 'null'::jsonb;end if;
  update private.album_photo_media_v3 set upload_started_at=clock_timestamp() where id=mid;
  return jsonb_build_object('path',m.storage_path,'size',m.byte_size,'sha256',m.content_sha256);
 elsif op='upload_metadata' then
  if m.uploader<>actor or m.state<>'pending' or m.upload_started_at is null or m.created_at<=now()-interval '1 hour' then return 'null'::jsonb;end if;
  select count(*) into object_count from storage.objects where bucket_id='sakura-album-photos-v3' and name=m.storage_path;
  if object_count<>1 then return 'null'::jsonb;end if;
  select version,metadata into v,obj from storage.objects where bucket_id='sakura-album-photos-v3' and name=m.storage_path;
  if v is null or length(v) not between 1 and 256 or obj->>'size' is distinct from m.byte_size::text or obj->>'mimetype' is distinct from 'image/jpeg' then return 'null'::jsonb;end if;
  return jsonb_build_object('id',m.id,'team',m.team_id,'album',m.album_id,'path',m.storage_path,'object_version',v,'byte_size',m.byte_size,'sha256',m.content_sha256);
 elsif op='finalize' then
  ver:=args->>'version';sha:=args->>'sha256';
  if m.uploader<>actor or m.state<>'pending' or m.upload_started_at is null or m.created_at<=now()-interval '1 hour'
   or ver is null or length(ver) not between 1 and 256 or sha is distinct from m.content_sha256 then return 'false'::jsonb;end if;
  select count(*) into object_count from storage.objects where bucket_id='sakura-album-photos-v3' and name=m.storage_path;
  if object_count<>1 then return 'false'::jsonb;end if;
  select version,metadata into v,obj from storage.objects where bucket_id='sakura-album-photos-v3' and name=m.storage_path;
  if v is distinct from ver or obj->>'size' is distinct from m.byte_size::text or obj->>'mimetype' is distinct from 'image/jpeg' then return 'false'::jsonb;end if;
  update private.album_photo_media_v3 set state='ready',object_version=ver where id=mid;
  return 'true'::jsonb;
 elsif op='object' then
  if m.state<>'ready' then return 'null'::jsonb;end if;
  select count(*) into object_count from storage.objects where bucket_id='sakura-album-photos-v3' and name=m.storage_path;
  if object_count<>1 then return 'null'::jsonb;end if;
  select version,metadata into v,obj from storage.objects where bucket_id='sakura-album-photos-v3' and name=m.storage_path;
  if v is distinct from m.object_version or obj->>'size' is distinct from m.byte_size::text or obj->>'mimetype' is distinct from 'image/jpeg' then return 'null'::jsonb;end if;
  return jsonb_build_object('id',m.id,'team',m.team_id,'album',m.album_id,'path',m.storage_path,'object_version',v,'byte_size',m.byte_size,'sha256',m.content_sha256);
 elsif op='withdraw' then
  if m.state not in ('ready','withdrawn') then return 'null'::jsonb;end if;
  if m.state='ready' then update private.album_photo_media_v3 set state='withdrawn',withdrawn_at=clock_timestamp(),withdrawn_by=actor where id=mid;end if;
  return jsonb_build_object('id',m.id,'path',m.storage_path,'version',m.object_version,'released',m.quota_released);
 elsif op='delete_probe' then
  if m.state<>'withdrawn' then return 'null'::jsonb;end if;
  select count(*) into object_count from storage.objects where bucket_id='sakura-album-photos-v3' and name=m.storage_path;
  if object_count=0 then return jsonb_build_object('id',m.id,'path',m.storage_path,'version',m.object_version,'absent',true);end if;
  if object_count<>1 or m.quota_released then return 'null'::jsonb;end if;
  select version,metadata into v,obj from storage.objects where bucket_id='sakura-album-photos-v3' and name=m.storage_path;
  if v is distinct from m.object_version or obj->>'size' is distinct from m.byte_size::text or obj->>'mimetype' is distinct from 'image/jpeg' then return 'null'::jsonb;end if;
  return jsonb_build_object('id',m.id,'path',m.storage_path,'version',v,'absent',false);
 elsif op='release' then
  -- For a completed immutable upload only, after trusted Storage deletion.
  -- The tombstone/unique path remains; begin and finalize can never reopen.
  if m.state<>'withdrawn' or (args->>'version') is distinct from m.object_version or exists(select 1 from storage.objects where bucket_id='sakura-album-photos-v3' and name=m.storage_path) then return 'false'::jsonb;end if;
  update private.album_photo_media_v3 set quota_released=true where id=mid;
  return 'true'::jsonb;
 end if;
 raise exception 'Unavailable' using errcode='42501';
end $$;
revoke all on function private.album_photo_scope_v3(uuid,uuid,uuid,boolean),private.album_photo_rate_v3(uuid,uuid,uuid,text),public.album_photo_dispatch_v3(text,uuid,uuid,uuid,uuid,jsonb) from public,anon,authenticated,service_role;
grant execute on function public.album_photo_dispatch_v3(text,uuid,uuid,uuid,uuid,jsonb) to service_role;

-- ALBUM_AFTER_GUARD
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
) q) is distinct from '43:fbb8b98d12e9d9db87035a6a8a0a3340' then raise exception 'Album after dependencies mismatch';end if;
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
) q) is distinct from '371:30da79c1292ff48991ebb5f1d2350668' then raise exception 'Album after existing mismatch';end if;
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
) q) is distinct from '72:8a55b09e0e00f2150bca3823918b5afe' then raise exception 'Album after album mismatch';end if;
end $album_guard$;
do $album_post$ begin
 if (select count(*) from private.album_photo_gate_v3)<>1 or exists(select from private.album_photo_gate_v3 where enabled) or
 exists(select from private.album_photo_albums_v3) or exists(select from private.album_photo_media_v3) or
 exists(select from private.album_photo_month_v3) or exists(select from private.album_photo_actor_day_v3) or
 (select count(*) from storage.buckets)<>2 or exists(select from storage.objects where bucket_id='sakura-album-photos-v3')
 then raise exception 'New album must be empty and OFF';end if;
end $album_post$;
select set_config('sakura.album_storage_oid','storage.objects'::regclass::oid::text,true);
select set_config('sakura.album_media_oid','private.album_photo_media_v3'::regclass::oid::text,true);
set local role authenticated;
do $album_client$ begin
 if not row_security_active(current_setting('sakura.album_storage_oid')::oid) or not row_security_active(current_setting('sakura.album_media_oid')::oid) then raise exception 'Album RLS inactive';end if;
 if has_function_privilege(current_user,'public.album_photo_dispatch_v3(text,uuid,uuid,uuid,uuid,jsonb)','execute') then raise exception 'Client album dispatch privilege';end if;
 begin perform public.album_photo_dispatch_v3('ready','00000000-0000-0000-0000-000000000000','00000000-0000-0000-0000-000000000000','00000000-0000-0000-0000-000000000000',null,'{}');raise exception 'Client album dispatch accepted';exception when insufficient_privilege then null;end;
 begin perform id from private.album_photo_media_v3 limit 1;raise exception 'Client album table accepted';exception when insufficient_privilege then null;end;
end $album_client$;
reset role;
set local role anon;
do $album_client$ begin
 if not row_security_active(current_setting('sakura.album_storage_oid')::oid) or not row_security_active(current_setting('sakura.album_media_oid')::oid) then raise exception 'Album RLS inactive';end if;
 if has_function_privilege(current_user,'public.album_photo_dispatch_v3(text,uuid,uuid,uuid,uuid,jsonb)','execute') then raise exception 'Client album dispatch privilege';end if;
 begin perform public.album_photo_dispatch_v3('ready','00000000-0000-0000-0000-000000000000','00000000-0000-0000-0000-000000000000','00000000-0000-0000-0000-000000000000',null,'{}');raise exception 'Client album dispatch accepted';exception when insufficient_privilege then null;end;
 begin perform id from private.album_photo_media_v3 limit 1;raise exception 'Client album table accepted';exception when insufficient_privilege then null;end;
end $album_client$;
reset role;
set local role service_role;
do $album_service$ begin
 if not has_function_privilege(current_user,'public.album_photo_dispatch_v3(text,uuid,uuid,uuid,uuid,jsonb)','execute') then raise exception 'Album service dispatch missing';end if;
 begin perform public.album_photo_dispatch_v3('ready','00000000-0000-0000-0000-000000000000','00000000-0000-0000-0000-000000000000','00000000-0000-0000-0000-000000000000',null,'{}');raise exception 'Disabled album accepted';exception when insufficient_privilege then null;end;
 begin perform id from private.album_photo_media_v3 limit 1;raise exception 'Direct service table access accepted';exception when insufficient_privilege then null;end;
end $album_service$;
reset role;
commit;
