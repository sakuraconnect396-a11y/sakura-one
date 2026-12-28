begin;
set local search_path=pg_catalog,public;set local lock_timeout='5s';set local statement_timeout='60s';
lock table private.historical_team_visibility_v1,private.historical_record_consents_v1,private.historical_record_departure_v1 in share row exclusive mode;
do $default_guard$ begin
 if (select count(*)::text||':'||md5(string_agg(component||':'||md5(contract::text),E'\n' order by component collate "C")) from (-- Read only: schema metadata and function digests, effective grants; never reads app rows or returns function bodies.
-- Run with search_path=pg_catalog,public in the SAME transaction on both catalogs.
with rels as (
 select c.*, n.nspname as schema_name, n.nspname||'.'||c.relname as key
 from pg_class c join pg_namespace n on n.oid=c.relnamespace
 where (n.nspname='public' and c.relname in
 ('teams','team_members','athletes','parent_links','competition_records','team_ranking_visibility_v1','team_ranking_consent_v1'))
 or (n.nspname='private' and c.relname in ('historical_team_visibility_v1','historical_record_consents_v1','historical_record_departure_v1'))
), funcs as (
 select p.*, n.nspname as schema_name,
 n.nspname||'.'||p.proname||'('||oidvectortypes(p.proargtypes)||')' as key
 from pg_proc p join pg_namespace n on n.oid=p.pronamespace
 where p.prokind='f' and (
 (n.nspname in ('public','private') and (p.proname ~ '(^ranking_.*_v1$|^historical_.*_v1$|^get_team_rankings$|^is_team_coach$|^is_team_member$|^diary_guard_113$|^can_manage_attendance$|^reset_ranking_consent_on_membership_change$)'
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
select component,contract from components order by component collate "C") s) is distinct from '211:6aefbe5db0697388c89fe101129a28f6' then raise exception 'Historical default catalog mismatch: before';end if;
end $default_guard$;
alter table private.historical_team_visibility_v1 alter column enabled set default true;

create or replace function private.historical_record_setting_v1(t uuid,v boolean default null) returns boolean
language plpgsql security definer set search_path='' as $$
begin
 if private.historical_record_actor_v1() is null or not private.ranking_coach_v1(t) then raise exception 'Access denied' using errcode='42501'; end if;
 if v is not null then insert into private.historical_team_visibility_v1 values(t,v)
 on conflict(team_id) do update set enabled=excluded.enabled; end if;
 return coalesce((select enabled from private.historical_team_visibility_v1 where team_id=t),true);
end $$;

create or replace function private.historical_record_consent_v1(t uuid,a uuid,v boolean default null,expected text default null)
returns jsonb language plpgsql security definer set search_path='' as $$
declare actor uuid:=private.historical_record_actor_v1(); actors uuid[]; s text; n bigint; is_active boolean; allowed boolean; data jsonb;
begin
 if actor is null then raise exception 'Access denied' using errcode='42501'; end if;
 select x.status='active' into is_active from public.athletes x where x.team_id=t and x.id=a for update;
 if is_active is true then actors:=private.historical_record_participants_v1(t,a);
 else select d.participants into actors from private.historical_record_departure_v1 d
  join public.athletes x on x.team_id=d.team_id and x.id=d.athlete_id
  where d.team_id=t and d.athlete_id=a and d.athlete_account=x.user_id and d.status=x.status; end if;
 if not coalesce(actor=any(actors),false) then raise exception 'Access denied' using errcode='42501'; end if;
 select snapshot,record_count into s,n from private.historical_record_snapshot_v1(t,a);
 if v is true then
  if is_active is not true or n not between 1 and 500 or s is distinct from expected or
   not coalesce((select enabled from private.historical_team_visibility_v1 where team_id=t),true)
  then raise exception 'Review current records before consent' using errcode='42501'; end if;
  insert into private.historical_record_consents_v1 values(t,a,actor,s)
  on conflict(team_id,athlete_id,actor_id) do update set snapshot=excluded.snapshot;
 elsif v is false then
  delete from private.historical_record_consents_v1 where team_id=t and athlete_id=a and actor_id=actor;
 end if;
 allowed:=exists(select 1 from private.historical_record_consents_v1 where team_id=t and athlete_id=a and actor_id=actor and snapshot=s);
 -- Forward preview only while active. A former participant needs only revoke,
 -- not the other participant's identity or any team data.
 if is_active is true and n between 1 and 500 then
  select jsonb_agg(jsonb_build_object('event',r.event,'unit',r.result_unit,'value',r.result_value,'date',r.competition_date,'wind',r.wind) order by r.id)
   into data from public.competition_records r where r.team_id=t and r.athlete_id=a and r.official and r.approval_status='approved'
   and r.result_unit in ('seconds','meters','points') and r.result_value>0 and r.result_value::text not in ('NaN','Infinity','-Infinity')
   and isfinite(r.competition_date) and (r.wind is null or (r.wind::text not in ('NaN','Infinity','-Infinity') and r.wind<=2))
   and length(r.event) between 1 and 120;
 end if;
 return jsonb_build_object('active',coalesce(is_active,false),'allowed',allowed,'team_enabled',coalesce((select enabled from private.historical_team_visibility_v1 where team_id=t),true),'snapshot',case when is_active then s else null end,
 'record_count',case when is_active then n else null end,'display_name',case when is_active then (select name from public.athletes where team_id=t and id=a) else null end,
 'records',coalesce(data,'[]'::jsonb));
end $$;

create or replace function private.historical_record_rows_v1(t uuid,ev text,un text)
returns table("position" bigint,display_name text,result_value numeric,result_unit text,result_date date)
language plpgsql stable security definer set search_path='' as $$
begin
 if private.historical_record_actor_v1() is null or not (private.ranking_coach_v1(t) or private.ranking_active_athlete_v1(t))
 or not coalesce((select enabled from private.historical_team_visibility_v1 where team_id=t),true)
 then raise exception 'Access denied' using errcode='42501'; end if;
 if ev is null or length(ev) not between 1 and 120 or un is null or un not in ('seconds','meters','points')
 then raise exception 'Invalid event' using errcode='22023'; end if;
 return query with best as (
 select distinct on (r.athlete_id) r.athlete_id,a.name,r.result_value,r.competition_date
 from public.competition_records r join public.athletes a on a.team_id=r.team_id and a.id=r.athlete_id
 where r.team_id=t and r.event=ev and r.result_unit=un and r.official and r.approval_status='approved'
 and r.result_value>0 and r.result_value::text not in ('NaN','Infinity','-Infinity') and isfinite(r.competition_date)
 and (r.wind is null or (r.wind::text not in ('NaN','Infinity','-Infinity') and r.wind<=2))
 and private.historical_record_visible_v1(t,a.id)
 order by r.athlete_id,case when un='seconds' then r.result_value else -r.result_value end,r.competition_date,r.id
 ), ranked as (select rank() over(order by case when un='seconds' then b.result_value else -b.result_value end) pos,b.* from best b)
 select b.pos,b.name,b.result_value,un,b.competition_date from ranked b
 where (private.ranking_coach_v1(t) or (select count(*) from ranked)>=3)
 order by b.pos,b.name,b.athlete_id limit 1000;
end $$;

create or replace function private.historical_record_options_v1(t uuid)
returns table(event text,result_unit text)
language plpgsql stable security definer set search_path='' as $$
begin
 if private.historical_record_actor_v1() is null or not (private.ranking_coach_v1(t) or private.ranking_active_athlete_v1(t))
 or not coalesce((select enabled from private.historical_team_visibility_v1 where team_id=t),true)
 then raise exception 'Access denied' using errcode='42501'; end if;
 return query select r.event,r.result_unit
 from public.competition_records r
 where r.team_id=t and r.official and r.approval_status='approved'
 and r.result_unit in ('seconds','meters','points') and length(r.event) between 1 and 120
 and r.result_value>0 and r.result_value::text not in ('NaN','Infinity','-Infinity') and isfinite(r.competition_date)
 and (r.wind is null or (r.wind::text not in ('NaN','Infinity','-Infinity') and r.wind<=2))
 and private.historical_record_visible_v1(t,r.athlete_id)
 group by r.event,r.result_unit
 having private.ranking_coach_v1(t) or count(distinct r.athlete_id)>=3
 order by r.event,r.result_unit limit 200;
end $$;
do $default_guard$ begin
 if (select count(*)::text||':'||md5(string_agg(component||':'||md5(contract::text),E'\n' order by component collate "C")) from (-- Read only: schema metadata and function digests, effective grants; never reads app rows or returns function bodies.
-- Run with search_path=pg_catalog,public in the SAME transaction on both catalogs.
with rels as (
 select c.*, n.nspname as schema_name, n.nspname||'.'||c.relname as key
 from pg_class c join pg_namespace n on n.oid=c.relnamespace
 where (n.nspname='public' and c.relname in
 ('teams','team_members','athletes','parent_links','competition_records','team_ranking_visibility_v1','team_ranking_consent_v1'))
 or (n.nspname='private' and c.relname in ('historical_team_visibility_v1','historical_record_consents_v1','historical_record_departure_v1'))
), funcs as (
 select p.*, n.nspname as schema_name,
 n.nspname||'.'||p.proname||'('||oidvectortypes(p.proargtypes)||')' as key
 from pg_proc p join pg_namespace n on n.oid=p.pronamespace
 where p.prokind='f' and (
 (n.nspname in ('public','private') and (p.proname ~ '(^ranking_.*_v1$|^historical_.*_v1$|^get_team_rankings$|^is_team_coach$|^is_team_member$|^diary_guard_113$|^can_manage_attendance$|^reset_ranking_consent_on_membership_change$)'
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
select component,contract from components order by component collate "C") s) is distinct from '211:07b34b8d538700e10f5a7943b63ebcc6' then raise exception 'Historical default catalog mismatch: after';end if;
end $default_guard$;

do $default_owner$ begin
 if exists(select from auth.sessions where id='00000000-0000-0000-0000-000000000000'::uuid or user_id='00000000-0000-0000-0000-000000000000'::uuid) or exists(select from public.team_members where user_id='00000000-0000-0000-0000-000000000000'::uuid) then raise exception 'Synthetic actor collision';end if;
end $default_owner$;
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000000',true);
select set_config('request.jwt.claims','{"sub":"00000000-0000-0000-0000-000000000000","session_id":"00000000-0000-0000-0000-000000000000","role":"authenticated"}',true);
do $default_auth$ declare z uuid:='00000000-0000-0000-0000-000000000000';begin
 if current_user<>'authenticated' or auth.uid() is distinct from z or not row_security_active('private.historical_team_visibility_v1'::regclass) or not row_security_active('private.historical_record_consents_v1'::regclass) then raise exception 'Historical default RLS inactive';end if;
 begin perform public.historical_record_setting_v1(z,true);raise exception 'Invalid setting accepted';exception when insufficient_privilege then null;end;
 begin perform public.historical_record_consent_v1(z,z,true,null);raise exception 'Invalid consent accepted';exception when insufficient_privilege then null;end;
 begin perform public.historical_record_rows_v1(z,'1500m','seconds');raise exception 'Invalid rank accepted';exception when insufficient_privilege then null;end;
 begin perform public.historical_record_options_v1(z);raise exception 'Invalid options accepted';exception when insufficient_privilege then null;end;
end $default_auth$;
reset role;
set local role anon;
do $default_anon$ declare z uuid:='00000000-0000-0000-0000-000000000000';begin
 begin perform public.historical_record_setting_v1(z,true);raise exception 'Anon setting accepted';exception when insufficient_privilege then null;end;
 begin perform public.historical_record_consent_v1(z,z,true,null);raise exception 'Anon consent accepted';exception when insufficient_privilege then null;end;
 begin perform public.historical_record_rows_v1(z,'1500m','seconds');raise exception 'Anon rank accepted';exception when insufficient_privilege then null;end;
 begin perform public.historical_record_options_v1(z);raise exception 'Anon options accepted';exception when insufficient_privilege then null;end;
end $default_anon$;
reset role;
commit;
