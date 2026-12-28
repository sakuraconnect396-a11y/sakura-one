begin;
set local search_path=pg_catalog,public;set local lock_timeout='5s';set local statement_timeout='60s';
do $former_guard$ begin
 if (select count(*)::text||':'||md5(string_agg(component||':'||md5(contract::text),E'\n' order by component collate "C")) from (-- Read only: schema metadata and function digests, effective grants; never reads app rows or returns function bodies.
-- Run with search_path=pg_catalog,public in the SAME transaction on both catalogs.
with rels as (
 select c.*, n.nspname as schema_name, n.nspname||'.'||c.relname as key
 from pg_class c join pg_namespace n on n.oid=c.relnamespace
 where (n.nspname='public' and c.relname in
 ('teams','team_members','athletes','parent_links','competition_records','training_logs','team_invites','team_ranking_visibility_v1','team_ranking_consent_v1'))
 or (n.nspname='private' and c.relname in ('historical_team_visibility_v1','historical_record_consents_v1','historical_record_departure_v1'))
), funcs as (
 select p.*, n.nspname as schema_name,
 n.nspname||'.'||p.proname||'('||oidvectortypes(p.proargtypes)||')' as key
 from pg_proc p join pg_namespace n on n.oid=p.pronamespace
 where p.prokind='f' and (
 (n.nspname in ('public','private') and (p.proname ~ '(^ranking_.*_v1$|^historical_.*_v1$|^former_athlete_.*_v1$|^create_invite$|^accept_invite$|^revoke_invite$|^get_team_rankings$|^is_team_coach$|^is_team_member$|^diary_guard_113$|^can_manage_attendance$|^reset_ranking_consent_on_membership_change$)'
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
select component,contract from components order by component collate "C") s) is distinct from '286:3e35648db7856f61fd7057d6515d13bd' then raise exception 'Former read catalog mismatch: before';end if;
end $former_guard$;
-- Read-only API candidate with validated sessions. No exit mutation/role changes.
-- Candidate only. This read path grants no team role, membership or paid entitlement.
create function private.former_athlete_archive_v1(
 p_kind text, p_team uuid, p_athlete uuid, p_before_date date, p_before_id uuid
) returns jsonb language plpgsql stable security definer set search_path='' as $$
declare
 actor uuid := private.historical_record_actor_v1();
 result jsonb;
begin
 if actor is null then
  raise exception 'Archive unavailable' using errcode='42501';
 end if;

 if p_kind='profiles' then
  if p_team is not null or p_athlete is not null or p_before_date is not null then
   raise exception 'Invalid archive request' using errcode='22023';
  end if;
  select coalesce(jsonb_agg(to_jsonb(page) order by page.athlete_id desc),'[]'::jsonb) into result
  from (
   select a.id as athlete_id,a.team_id,t.name as team_name,a.status
   from public.athletes a join public.teams t on t.id=a.team_id
   where a.user_id=actor and a.status in ('graduated','withdrawn')
     and (p_before_id is null or a.id<p_before_id)
   order by a.id desc limit 51
  ) page;
  return result;
 end if;

 if p_kind is null or p_kind not in ('diary','competition','pb') or p_team is null or p_athlete is null
   or (p_before_date is null) <> (p_before_id is null) then
  raise exception 'Invalid archive request' using errcode='22023';
 end if;

 if not exists(select 1 from public.athletes a
   where a.team_id=p_team and a.id=p_athlete and a.user_id=actor and a.status in ('graduated','withdrawn')) then
  -- Identical error for unknown, active, another team, or another person's archive.
  raise exception 'Archive unavailable' using errcode='42501';
 end if;

 if p_kind='diary' then
  select coalesce(jsonb_agg(to_jsonb(page) order by page.record_date desc,page.id desc),'[]'::jsonb) into result
  from (
   select l.id,l.log_date as record_date,l.detail,l.distance_km,l.duration_minutes
   from public.training_logs l
   where l.team_id=p_team and l.athlete_id=p_athlete
     and (p_before_date is null or (l.log_date,l.id)<(p_before_date,p_before_id))
   order by l.log_date desc,l.id desc limit 51
  ) page;
 elsif p_kind='pb' then
  -- Choose the winner per exact event/unit before paging. Other history remains visible
  -- under competition; a reference result or excess tailwind does not become a PB.
  with best as (
   select distinct on (r.event,r.result_unit) r.id,r.competition_date as record_date,
    r.competition_name,r.event,r.result_value,r.result_unit,r.wind,r.official
   from public.competition_records r
   where r.team_id=p_team and r.athlete_id=p_athlete and r.approval_status='approved' and r.official
    and r.result_unit in ('seconds','meters','points') and r.result_value>0 and r.result_value<=1000000
    and (r.wind is null or r.wind<=2)
   order by r.event,r.result_unit,
    case when r.result_unit='seconds' then r.result_value else -r.result_value end,
    r.competition_date,r.id
  ), page as (
   select * from best where p_before_date is null or (record_date,id)<(p_before_date,p_before_id)
   order by record_date desc,id desc limit 51
  )
  select coalesce(jsonb_agg(to_jsonb(page) order by page.record_date desc,page.id desc),'[]'::jsonb) into result from page;
 else
  select coalesce(jsonb_agg(to_jsonb(page) order by page.record_date desc,page.id desc),'[]'::jsonb) into result
  from (
   select r.id,r.competition_date as record_date,r.competition_name,r.event,r.result_value,r.result_unit,r.wind,r.official
   from public.competition_records r
   where r.team_id=p_team and r.athlete_id=p_athlete and r.approval_status='approved'
     and (p_before_date is null or (r.competition_date,r.id)<(p_before_date,p_before_id))
   order by r.competition_date desc,r.id desc limit 51
  ) page;
 end if;
 return result;
end $$;

revoke all on function private.former_athlete_archive_v1(text,uuid,uuid,date,uuid) from public,anon,authenticated;
grant execute on function private.former_athlete_archive_v1(text,uuid,uuid,date,uuid) to authenticated;

-- Narrow API wrapper. The privileged implementation stays out of exposed schemas.
create function public.former_athlete_archive_v1(
 p_kind text, p_team uuid default null, p_athlete uuid default null,
 p_before_date date default null, p_before_id uuid default null
) returns jsonb language sql stable security invoker set search_path='' as $$
 select private.former_athlete_archive_v1(p_kind,p_team,p_athlete,p_before_date,p_before_id)
$$;
revoke all on function public.former_athlete_archive_v1(text,uuid,uuid,date,uuid) from public,anon,authenticated;
grant execute on function public.former_athlete_archive_v1(text,uuid,uuid,date,uuid) to authenticated;

-- Candidate only. Inspect the affected links, not the underlying people or records.
create function private.former_athlete_exit_preview_v1(p_team uuid,p_athlete uuid,p_status text)
returns jsonb language plpgsql stable security definer set search_path='' as $$
declare
 target public.athletes%rowtype;
 result jsonb;
begin
 if private.historical_record_actor_v1() is null or not public.is_team_coach(p_team) then
  raise exception 'Exit preview unavailable' using errcode='42501';
 end if;
 select a.* into target from public.athletes a where a.team_id=p_team and a.id=p_athlete;
 if not found then
  raise exception 'Exit preview unavailable' using errcode='42501';
 end if;
 if p_status is null or p_status not in ('graduated','withdrawn') then
  raise exception 'Invalid exit status' using errcode='22023';
 end if;
 if target.status not in ('active','paused') then
  raise exception 'Athlete is no longer enrolled' using errcode='55000';
 end if;
 with guardians as (
  select p.parent_user_id, exists(select from public.team_members m where m.team_id=p.team_id and m.user_id=p.parent_user_id and m.role='parent') as has_parent_role,
   exists(select 1 from public.parent_links sibling join public.athletes a
     on a.team_id=sibling.team_id and a.id=sibling.athlete_id
    where sibling.team_id=p_team and sibling.athlete_id<>p_athlete
      and sibling.parent_user_id=p.parent_user_id and a.status in ('active','paused')) as has_sibling
  from public.parent_links p
  where p.team_id=p_team and p.athlete_id=p_athlete
 )
 select jsonb_build_object(
  'current_status',target.status,
  'requested_status',p_status,
  'athlete_has_account',target.user_id is not null,
  'guardian_links',count(*),
  'guardians_with_other_enrolled_athletes',count(*) filter(where has_sibling),
  'parent_team_memberships_without_other_enrolled_athletes',count(*) filter(where has_parent_role and not has_sibling),
  'pending_invites',(select count(*) from public.team_invites i where i.team_id=p_team and i.athlete_id=p_athlete
     and i.used_at is null and i.revoked_at is null and i.expires_at>statement_timestamp())
 ) into result from guardians;
 return result;
end $$;
revoke all on function private.former_athlete_exit_preview_v1(uuid,uuid,text) from public,anon,authenticated;
grant execute on function private.former_athlete_exit_preview_v1(uuid,uuid,text) to authenticated;
create function public.former_athlete_exit_preview_v1(p_team uuid,p_athlete uuid,p_status text)
returns jsonb language sql stable security invoker set search_path='' as $$
 select private.former_athlete_exit_preview_v1(p_team,p_athlete,p_status)
$$;
revoke all on function public.former_athlete_exit_preview_v1(uuid,uuid,text) from public,anon,authenticated;
grant execute on function public.former_athlete_exit_preview_v1(uuid,uuid,text) to authenticated;
do $former_guard$ begin
 if (select count(*)::text||':'||md5(string_agg(component||':'||md5(contract::text),E'\n' order by component collate "C")) from (-- Read only: schema metadata and function digests, effective grants; never reads app rows or returns function bodies.
-- Run with search_path=pg_catalog,public in the SAME transaction on both catalogs.
with rels as (
 select c.*, n.nspname as schema_name, n.nspname||'.'||c.relname as key
 from pg_class c join pg_namespace n on n.oid=c.relnamespace
 where (n.nspname='public' and c.relname in
 ('teams','team_members','athletes','parent_links','competition_records','training_logs','team_invites','team_ranking_visibility_v1','team_ranking_consent_v1'))
 or (n.nspname='private' and c.relname in ('historical_team_visibility_v1','historical_record_consents_v1','historical_record_departure_v1'))
), funcs as (
 select p.*, n.nspname as schema_name,
 n.nspname||'.'||p.proname||'('||oidvectortypes(p.proargtypes)||')' as key
 from pg_proc p join pg_namespace n on n.oid=p.pronamespace
 where p.prokind='f' and (
 (n.nspname in ('public','private') and (p.proname ~ '(^ranking_.*_v1$|^historical_.*_v1$|^former_athlete_.*_v1$|^create_invite$|^accept_invite$|^revoke_invite$|^get_team_rankings$|^is_team_coach$|^is_team_member$|^diary_guard_113$|^can_manage_attendance$|^reset_ranking_consent_on_membership_change$)'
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
select component,contract from components order by component collate "C") s) is distinct from '290:00aba520cee0f8f62b71d448d1a4353c' then raise exception 'Former read catalog mismatch: after';end if;
end $former_guard$;

do $former_owner$ begin
 if exists(select from auth.sessions where id='00000000-0000-0000-0000-000000000000'::uuid or user_id='00000000-0000-0000-0000-000000000000'::uuid) then raise exception 'Synthetic actor collision';end if;
end $former_owner$;
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000000',true);
select set_config('request.jwt.claims','{"sub":"00000000-0000-0000-0000-000000000000","session_id":"00000000-0000-0000-0000-000000000000","role":"authenticated"}',true);
do $former_auth$ declare z uuid:='00000000-0000-0000-0000-000000000000';begin
 if current_user<>'authenticated' or auth.uid() is distinct from z or not row_security_active('public.athletes'::regclass) or not row_security_active('public.training_logs'::regclass) or not row_security_active('public.competition_records'::regclass) then raise exception 'Former read RLS inactive';end if;
 begin perform public.former_athlete_archive_v1('profiles');raise exception 'Invalid archive accepted';exception when insufficient_privilege then null;end;
 begin perform public.former_athlete_exit_preview_v1(z,z,'graduated');raise exception 'Invalid preview accepted';exception when insufficient_privilege then null;end;
end $former_auth$;
reset role;
set local role anon;
do $former_anon$ declare z uuid:='00000000-0000-0000-0000-000000000000';begin
 begin perform public.former_athlete_archive_v1('profiles');raise exception 'Anon archive accepted';exception when insufficient_privilege then null;end;
 begin perform public.former_athlete_exit_preview_v1(z,z,'graduated');raise exception 'Anon preview accepted';exception when insufficient_privilege then null;end;
end $former_anon$;
reset role;
commit;
