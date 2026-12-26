-- Beta only, no actual messages or cutover rows modified.
begin;
set local search_path=pg_catalog,public;
set local standard_conforming_strings=on;
set local lock_timeout='5s';
set local statement_timeout='60s';
lock table public.teams,public.team_members,public.athletes,public.parent_links,public.athlete_locations,public.team_locations,private.chat_dispatch_v1,private.chat_dispatch_recipients_v1,private.team_messages_052,private.legacy_chat_readonly_v1 in share row exclusive mode;
do $chat_guard$ begin
 if (select count(*)::text||':'||md5(string_agg(component||':'||md5(contract::text),E'\n' order by component collate "C")) from (-- Read only: schema metadata and function digests, effective grants; never reads app rows or returns function bodies.
-- Run with search_path=pg_catalog,public in the SAME transaction on both catalogs.
with rels as (
 select c.*, n.nspname as schema_name, n.nspname||'.'||c.relname as key
 from pg_class c join pg_namespace n on n.oid=c.relnamespace
 where (n.nspname='public' and c.relname in
 ('teams','team_members','athletes','parent_links','team_locations','athlete_locations','chat_rooms','chat_room_members','chat_messages'))
 or (n.nspname='private' and c.relname in ('chat_dispatch_v1','chat_dispatch_recipients_v1','team_messages_052','legacy_chat_readonly_v1'))
), funcs as (
 select p.*, n.nspname as schema_name,
 n.nspname||'.'||p.proname||'('||oidvectortypes(p.proargtypes)||')' as key
 from pg_proc p join pg_namespace n on n.oid=p.pronamespace
 where p.prokind='f' and (
 (n.nspname in ('public','private') and (p.proname ~ '(^.*chat.*_v1$|^team_message.*_052$|^team_poll_access_052$|^is_team_coach$|^is_team_member$)'
 or p.oid in (select tgfoid from pg_trigger where tgrelid in (select oid from rels) and not tgisinternal)))
 or (n.nspname='auth' and p.proname='uid'))
), components as (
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
select component,contract from components order by component collate "C") s) is distinct from '199:5778b378c3cdc704c56d818e19e1144e' then raise exception 'Chat receipt catalog mismatch: before';end if;
end $chat_guard$;
-- Exact, read-only acknowledgement. No body, recipient list or information
-- about another user's message; a missing row does not authorize a new ID.
create function public.get_chat_dispatch_receipt_v1(p_team uuid,p_id uuid)
returns boolean language plpgsql stable security definer set search_path='' as $$
declare actor uuid:=auth.uid(); caller_kind text;
begin
 caller_kind:=private.team_message_role_052(p_team,actor);
 if actor is null or caller_kind is null then
  raise exception 'Membership required' using errcode='42501';
 end if;
 return exists(select 1 from private.chat_dispatch_v1 d
  where d.team_id=p_team and d.id=p_id and d.author_id=actor and d.author_role=caller_kind
  and (d.scope<>'group_reply' or exists(select 1 from private.chat_group_scope_v1(p_team,d.reply_to,actor) g where g.kind=caller_kind)));
end $$;
revoke all on function public.get_chat_dispatch_receipt_v1(uuid,uuid) from public,anon,authenticated;
grant execute on function public.get_chat_dispatch_receipt_v1(uuid,uuid) to authenticated;
create or replace function private.set_legacy_chat_readonly_v1(t uuid,enabled boolean) returns void
language plpgsql security definer set search_path='' as $$
declare target record; mounted integer:=0;
begin
 if t is null or enabled is null or not exists(select 1 from public.teams x where x.id=t)
 then raise exception 'Invalid cutover team' using errcode='22023'; end if;
 perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('legacy_chat_cutover_v1:'||t::text,0));
 if not enabled then delete from private.legacy_chat_readonly_v1 x where x.team_id=t; return; end if;
 if to_regprocedure('public.send_chat_dispatch_v1(uuid,uuid,text,uuid,text,text,boolean)') is null
  or to_regprocedure('public.list_chat_dispatch_v1(uuid,timestamptz,uuid)') is null
  or to_regprocedure('public.get_chat_dispatch_receipt_v1(uuid,uuid)') is null
  or not has_function_privilege('authenticated','public.send_chat_dispatch_v1(uuid,uuid,text,uuid,text,text,boolean)','EXECUTE')
  or not has_function_privilege('authenticated','public.list_chat_dispatch_v1(uuid,timestamptz,uuid)','EXECUTE')
  or not has_function_privilege('authenticated','public.get_chat_dispatch_receipt_v1(uuid,uuid)','EXECUTE')
 then raise exception 'Scoped chat API prerequisites not met'; end if;
 if num_nonnulls(to_regclass('public.chat_rooms'),to_regclass('public.chat_room_members'),to_regclass('public.chat_messages')) not in (0,3)
 then raise exception 'Room chat installation is incomplete'; end if;
 for target in select * from (values
  ('private.team_messages_052','legacy_team_readonly_v1','private.guard_legacy_team_chat_v1()',31),
  ('public.chat_rooms','legacy_room_readonly_v1','private.guard_legacy_room_chat_v1()',31),
  ('public.chat_room_members','legacy_room_members_readonly_v1','private.guard_legacy_room_chat_v1()',23),
  ('public.chat_messages','legacy_room_messages_readonly_v1','private.guard_legacy_room_chat_v1()',31)
 ) as expected(relation,trigger_name,handler,bits)
 loop
  if to_regclass(target.relation) is null then continue; end if;
  mounted:=mounted+1;
  if not exists (select 1 from pg_catalog.pg_trigger g where g.tgrelid=to_regclass(target.relation)
    and g.tgname=target.trigger_name and g.tgfoid=to_regprocedure(target.handler)
    and g.tgenabled in ('O','A') and g.tgtype=target.bits and g.tgqual is null and g.tgattr::text='')
  then raise exception 'Legacy chat guard missing or inactive: %',target.relation; end if;
 end loop;
 if mounted=0 then raise exception 'No legacy chat is installed'; end if;
 insert into private.legacy_chat_readonly_v1(team_id) values(t) on conflict do nothing;
end $$;

do $chat_guard$ begin
 if (select count(*)::text||':'||md5(string_agg(component||':'||md5(contract::text),E'\n' order by component collate "C")) from (-- Read only: schema metadata and function digests, effective grants; never reads app rows or returns function bodies.
-- Run with search_path=pg_catalog,public in the SAME transaction on both catalogs.
with rels as (
 select c.*, n.nspname as schema_name, n.nspname||'.'||c.relname as key
 from pg_class c join pg_namespace n on n.oid=c.relnamespace
 where (n.nspname='public' and c.relname in
 ('teams','team_members','athletes','parent_links','team_locations','athlete_locations','chat_rooms','chat_room_members','chat_messages'))
 or (n.nspname='private' and c.relname in ('chat_dispatch_v1','chat_dispatch_recipients_v1','team_messages_052','legacy_chat_readonly_v1'))
), funcs as (
 select p.*, n.nspname as schema_name,
 n.nspname||'.'||p.proname||'('||oidvectortypes(p.proargtypes)||')' as key
 from pg_proc p join pg_namespace n on n.oid=p.pronamespace
 where p.prokind='f' and (
 (n.nspname in ('public','private') and (p.proname ~ '(^.*chat.*_v1$|^team_message.*_052$|^team_poll_access_052$|^is_team_coach$|^is_team_member$)'
 or p.oid in (select tgfoid from pg_trigger where tgrelid in (select oid from rels) and not tgisinternal)))
 or (n.nspname='auth' and p.proname='uid'))
), components as (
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
select component,contract from components order by component collate "C") s) is distinct from '200:68339515d7cef68f72ea260d74b7a312' then raise exception 'Chat receipt catalog mismatch: after';end if;
end $chat_guard$;

do $chat_no_actor$ begin
 if exists(select from public.team_members where user_id='00000000-0000-0000-0000-000000000000'::uuid) then raise exception 'Synthetic actor collision';end if;
end $chat_no_actor$;
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000000',true);
select set_config('request.jwt.claims','{"sub":"00000000-0000-0000-0000-000000000000","role":"authenticated"}',true);
do $chat_auth$ declare t uuid:='00000000-0000-0000-0000-000000000000';begin
 if current_user<>'authenticated' or auth.uid() is distinct from t then raise exception 'Unexpected chat actor';end if;
 if not row_security_active('private.chat_dispatch_v1'::regclass) or not row_security_active('private.chat_dispatch_recipients_v1'::regclass) or not row_security_active('private.team_messages_052'::regclass) then raise exception 'Chat RLS inactive';end if;
 if exists(select from public.list_chat_dispatch_v1(t,null,null)) then raise exception 'Nonmember inbox exposed';end if;
 begin perform public.get_chat_dispatch_receipt_v1(t,t);raise exception 'Nonmember receipt accepted';exception when insufficient_privilege then null;end;
 begin perform public.preview_chat_dispatch_v1(t,'broadcast',null);raise exception 'Nonmember preview accepted';exception when insufficient_privilege then null;end;
 begin perform public.list_legacy_team_chat_v1(t,null,null);raise exception 'Nonmember archive accepted';exception when insufficient_privilege then null;end;
 if has_function_privilege(current_user,'private.set_legacy_chat_readonly_v1(uuid,boolean)','execute') then raise exception 'Browser cutover permission';end if;
end $chat_auth$;
reset role;
set local role anon;
select set_config('request.jwt.claim.sub','',true);
select set_config('request.jwt.claims','{"role":"anon"}',true);
do $chat_anon$ declare t uuid:='00000000-0000-0000-0000-000000000000';begin
 if current_user<>'anon' or auth.uid() is not null then raise exception 'Unexpected anonymous actor';end if;
 begin perform public.get_chat_dispatch_receipt_v1(t,t);raise exception 'Anonymous receipt accepted';exception when insufficient_privilege then null;end;
 begin perform public.list_chat_dispatch_v1(t,null,null);raise exception 'Anonymous inbox accepted';exception when insufficient_privilege then null;end;
 begin perform public.list_legacy_team_chat_v1(t,null,null);raise exception 'Anonymous archive accepted';exception when insufficient_privilege then null;end;
end $chat_anon$;
reset role;
commit;
