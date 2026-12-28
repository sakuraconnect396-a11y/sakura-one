begin;
set local search_path=pg_catalog,public;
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
select component,contract from components order by component collate "C") s) is distinct from '200:68339515d7cef68f72ea260d74b7a312' then raise exception 'Chat receipt catalog mismatch: before';end if;
end $chat_guard$;
-- Existing send-time recipient snapshots are the only source of unread state.
-- No push, no message body/name copied to notifications, no changes to legacy notices.

alter table private.chat_dispatch_recipients_v1 add column read_at timestamptz;
create index chat_dispatch_v1_unread_actor on private.chat_dispatch_recipients_v1(user_id,message_id) where read_at is null;
-- Match list_chat_dispatch_v1's recipient branch exactly, additionally excluding
-- the sender and withdrawn messages. The caller is always auth.uid().
create function private.chat_visible_incoming_v1(p_team uuid,p_ids uuid[] default null)
returns table(message_id uuid,read_at timestamptz)
language sql stable security invoker set search_path='' as $$
 select r.message_id,r.read_at
 from private.chat_dispatch_recipients_v1 r
 join private.chat_dispatch_v1 d on d.id=r.message_id
 left join private.chat_dispatch_v1 thread on thread.id=d.reply_to and thread.team_id=d.team_id
 cross join lateral (select private.team_message_role_052(d.team_id,auth.uid()) kind) a
 where r.user_id=auth.uid() and a.kind is not null and r.role=a.kind
  and d.author_id<>auth.uid() and d.withdrawn_at is null
  and (p_team is null or d.team_id=p_team)
  and (p_ids is null or d.id=any(p_ids))
  and ((d.scope<>'group_reply' and a.kind=private.chat_dispatch_target_v1(d.team_id,d.scope,d.subject,auth.uid()))
   or (d.scope='group_reply' and thread.discussion and
      ((a.kind='coach' and thread.author_id=auth.uid())
       or (a.kind in ('athlete','parent') and a.kind=private.chat_dispatch_target_v1(thread.team_id,thread.scope,thread.subject,auth.uid())))))
$$;
revoke all on function private.chat_visible_incoming_v1(uuid,uuid[]) from public,anon,authenticated;

create function public.get_chat_unread_total_v1()
returns integer language plpgsql stable security definer set search_path='' as $$
begin
 if auth.uid() is null then raise exception 'Membership required' using errcode='42501';end if;
 return (select count(*)::integer from (select 1 from private.chat_visible_incoming_v1(null,null) where read_at is null limit 1000) s);
end $$;
create function public.get_chat_unread_v1(p_team uuid,p_ids uuid[] default '{}'::uuid[])
returns jsonb language plpgsql stable security definer set search_path='' as $$
begin
 if auth.uid() is null or private.team_message_role_052(p_team,auth.uid()) is null then raise exception 'Membership required' using errcode='42501';end if;
 if p_ids is null or cardinality(p_ids)>30 or array_position(p_ids,null) is not null or cardinality(p_ids)<>(select count(distinct x) from unnest(p_ids) x) then raise exception 'Invalid message IDs' using errcode='22023';end if;
 return jsonb_build_object('count',(select count(*) from (select 1 from private.chat_visible_incoming_v1(p_team,null) where read_at is null limit 1000) s),
  'unread_ids',(select coalesce(jsonb_agg(message_id order by message_id),'[]'::jsonb) from private.chat_visible_incoming_v1(p_team,p_ids) where read_at is null),
  'visible_ids',(select coalesce(jsonb_agg(message_id order by message_id),'[]'::jsonb) from private.chat_visible_incoming_v1(p_team,p_ids)));
end $$;
create function public.mark_chat_read_v1(p_team uuid,p_ids uuid[])
returns boolean language plpgsql security definer set search_path='' as $$
declare actor uuid:=auth.uid(); permitted boolean;
begin
 if actor is null or private.team_message_role_052(p_team,actor) is null then raise exception 'Membership required' using errcode='42501';end if;
 if p_ids is null or cardinality(p_ids) not between 1 and 30 or array_position(p_ids,null) is not null or cardinality(p_ids)<>(select count(distinct x) from unnest(p_ids) x) then raise exception 'Invalid message IDs' using errcode='22023';end if;
 -- Never mark an unseen or unauthorized ID, and never partially acknowledge
 -- a stale batch. Already-read IDs are idempotent and retain their timestamp.
 with eligible as materialized(select v.message_id from private.chat_visible_incoming_v1(p_team,p_ids) v),
 changed as (update private.chat_dispatch_recipients_v1 r set read_at=clock_timestamp()
 where r.user_id=actor and r.read_at is null and r.message_id in (select message_id from eligible)
 and (select count(*) from eligible)=cardinality(p_ids) returning r.message_id)
 select (select count(*) from eligible)=cardinality(p_ids) into permitted;
 return permitted;
end $$;
revoke all on function public.get_chat_unread_total_v1(),public.get_chat_unread_v1(uuid,uuid[]),public.mark_chat_read_v1(uuid,uuid[]) from public,anon,authenticated;
grant execute on function public.get_chat_unread_total_v1(),public.get_chat_unread_v1(uuid,uuid[]),public.mark_chat_read_v1(uuid,uuid[]) to authenticated;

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
select component,contract from components order by component collate "C") s) is distinct from '206:a7a67cd8843b9dba629485ea067d0532' then raise exception 'Chat receipt catalog mismatch: after';end if;
end $chat_guard$;

do $no_actor$ begin
 if exists(select from public.team_members where user_id='00000000-0000-0000-0000-000000000000'::uuid) then raise exception 'Synthetic actor collision';end if;
end $no_actor$;
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000000',true);
select set_config('request.jwt.claims','{"sub":"00000000-0000-0000-0000-000000000000","role":"authenticated"}',true);
do $probe$ declare z uuid:='00000000-0000-0000-0000-000000000000';begin
 if auth.uid() is distinct from z or current_user<>'authenticated' or not row_security_active('private.chat_dispatch_recipients_v1'::regclass) then raise exception 'Unexpected actor or RLS inactive';end if;
 if public.get_chat_unread_total_v1()<>0 then raise exception 'Nonmember count exposed';end if;
 begin perform public.get_chat_unread_v1(z,array[z]);raise exception 'Nonmember unread accepted';exception when insufficient_privilege then null;end;
 begin perform public.mark_chat_read_v1(z,array[z]);raise exception 'Nonmember write accepted';exception when insufficient_privilege then null;end;
 if has_function_privilege(current_user,'private.chat_visible_incoming_v1(uuid,uuid[])','execute') or has_column_privilege(current_user,'private.chat_dispatch_recipients_v1','read_at','UPDATE') then raise exception 'Private read access exposed';end if;
end $probe$;
reset role;
set local role anon;
select set_config('request.jwt.claim.sub','',true);
select set_config('request.jwt.claims','{"role":"anon"}',true);
do $anon$ declare z uuid:='00000000-0000-0000-0000-000000000000';begin
 begin perform public.get_chat_unread_total_v1();raise exception 'Anon count accepted';exception when insufficient_privilege then null;end;
 begin perform public.get_chat_unread_v1(z,array[z]);raise exception 'Anon read accepted';exception when insufficient_privilege then null;end;
 begin perform public.mark_chat_read_v1(z,array[z]);raise exception 'Anon write accepted';exception when insufficient_privilege then null;end;
end $anon$;
reset role;
commit;
