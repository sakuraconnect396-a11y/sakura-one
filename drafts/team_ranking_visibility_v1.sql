-- Candidate only. Catalog review and isolated verification before deployment.
-- Existing private.shared_distance_ranking and training_ranking_preferences must be inspected.
-- This migration intentionally never publishes historical records or raw logs.
begin;
create schema if not exists private;
create table public.team_ranking_visibility_v1 (
 team_id uuid not null references public.teams(id),
 ranking_key text not null check(ranking_key in ('competition','distance') or ranking_key ~ '^metric:[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'),
 enabled boolean not null default false,
 primary key(team_id,ranking_key)
);
create table public.team_ranking_consent_v1 (
 team_id uuid not null, athlete_id uuid not null, user_id uuid not null,
 ranking_key text not null,
 allowed boolean not null default false,
 primary key(team_id,athlete_id,user_id,ranking_key),
 foreign key(team_id,athlete_id) references public.athletes(team_id,id),
 foreign key(team_id,ranking_key) references public.team_ranking_visibility_v1(team_id,ranking_key)
);
alter table public.team_ranking_visibility_v1 enable row level security;
alter table public.team_ranking_consent_v1 enable row level security;
-- No direct API table access. The private functions below are the only path;
-- public invoker wrappers do not grant underlying raw records access.
revoke all on public.team_ranking_visibility_v1,public.team_ranking_consent_v1 from public,anon,authenticated;

create function private.ranking_active_athlete_v1(t uuid) returns boolean
language sql stable security definer set search_path='' as $$
 select auth.uid() is not null and exists(
 select 1 from public.team_members m join public.athletes a on a.team_id=m.team_id and a.user_id=m.user_id
 where m.team_id=t and m.user_id=auth.uid() and m.role='athlete' and a.status='active')
$$;
create function private.ranking_key_valid_v1(t uuid,k text) returns boolean
language sql stable security definer set search_path='' as $$
 select coalesce(k in ('competition','distance') or exists(
 select 1 from public.training_metric_definitions m where m.team_id=t and m.active and 'metric:'||m.id::text=k),false)
$$;
create function private.ranking_coach_v1(t uuid) returns boolean
language sql stable security definer set search_path='' as $$
 select auth.uid() is not null and exists(select 1 from public.team_members m where m.team_id=t and m.user_id=auth.uid() and m.role='coach')
$$;
create function private.ranking_enabled_v1(t uuid,k text) returns boolean
language sql stable security definer set search_path='' as $$
 select private.ranking_key_valid_v1(t,k) and exists(select 1 from public.team_ranking_visibility_v1 s where s.team_id=t and s.ranking_key=k and s.enabled)
$$;
-- All required consent is explicit and per ranking type/metric. A linked active
-- parent must also grant consent; no legacy training consent is silently reused.
create function private.ranking_consent_ok_v1(t uuid,a uuid,k text) returns boolean
language sql stable security definer set search_path='' as $$
 select exists(
 select 1 from public.athletes x join public.team_members m on m.team_id=x.team_id and m.user_id=x.user_id and m.role='athlete'
 join public.team_ranking_consent_v1 c on c.team_id=x.team_id and c.athlete_id=x.id and c.user_id=x.user_id and c.ranking_key=k and c.allowed
 where x.team_id=t and x.id=a and x.status='active')
 and not exists(
 select 1 from public.parent_links l join public.team_members m on m.team_id=l.team_id and m.user_id=l.parent_user_id and m.role='parent'
 where l.team_id=t and l.athlete_id=a and not exists(
 select 1 from public.team_ranking_consent_v1 c where c.team_id=t and c.athlete_id=a and c.user_id=l.parent_user_id and c.ranking_key=k and c.allowed))
$$;
create function private.ranking_read_settings_v1(t uuid)
returns table(ranking_key text,label text,unit text,enabled boolean)
language plpgsql stable security definer set search_path='' as $$
begin
 if not private.ranking_coach_v1(t) and not private.ranking_active_athlete_v1(t) then
  raise exception 'Access denied' using errcode='42501'; end if;
 return query
 with kinds(k,n,u) as (
 select 'competition'::text,'競技記録'::text,''::text union all select 'distance','走行距離','km'
 union all select 'metric:'||m.id::text,m.label,m.unit from public.training_metric_definitions m where m.team_id=t and m.active)
 select k,n,u,coalesce(s.enabled,false) from kinds left join public.team_ranking_visibility_v1 s on s.team_id=t and s.ranking_key=k
 where private.ranking_coach_v1(t) or s.enabled is true order by k;
end $$;
create function private.ranking_set_visibility_v1(t uuid,k text,v boolean) returns boolean
language plpgsql security definer set search_path='' as $$
begin
 if not private.ranking_coach_v1(t) then raise exception 'Access denied' using errcode='42501'; end if;
 if v is null or not private.ranking_key_valid_v1(t,k) then raise exception 'Invalid selection' using errcode='22023'; end if;
 insert into public.team_ranking_visibility_v1(team_id,ranking_key,enabled) values(t,k,v)
 on conflict(team_id,ranking_key) do update set enabled=excluded.enabled;
 return v;
end $$;
create function private.ranking_own_consent_v1(t uuid,a uuid,k text,v boolean default null) returns boolean
language plpgsql security definer set search_path='' as $$
declare allowed_now boolean;
begin
 if auth.uid() is null or not exists(select 1 from public.athletes x where x.team_id=t and x.id=a and x.status='active' and (
  (x.user_id=auth.uid() and private.ranking_active_athlete_v1(t)) or
  exists(select 1 from public.parent_links l join public.team_members m on m.team_id=l.team_id and m.user_id=l.parent_user_id and m.role='parent'
    where l.team_id=t and l.athlete_id=a and l.parent_user_id=auth.uid()))) then raise exception 'Access denied' using errcode='42501'; end if;
 if not private.ranking_key_valid_v1(t,k) then raise exception 'Invalid selection' using errcode='22023'; end if;
 if v is not null then
  if v and not private.ranking_enabled_v1(t,k) then raise exception 'Ranking not enabled' using errcode='42501'; end if;
  -- Keep revocation accessible when a team turns off a ranking.
  if not exists(select 1 from public.team_ranking_visibility_v1 s where s.team_id=t and s.ranking_key=k) then return false; end if;
  insert into public.team_ranking_consent_v1(team_id,athlete_id,user_id,ranking_key,allowed) values(t,a,auth.uid(),k,v)
  on conflict(team_id,athlete_id,user_id,ranking_key) do update set allowed=excluded.allowed;
 end if;
 select c.allowed into allowed_now from public.team_ranking_consent_v1 c where c.team_id=t and c.athlete_id=a and c.user_id=auth.uid() and c.ranking_key=k;
 return coalesce(allowed_now,false);
end $$;
-- Revoking links or roles must not automatically restore a person's prior consent on rejoin.
create function private.ranking_reset_member_v1() returns trigger language plpgsql security definer set search_path='' as $$
begin delete from public.team_ranking_consent_v1 where team_id=old.team_id and user_id=old.user_id; return old; end $$;
create trigger ranking_visibility_member_delete_v1 after delete on public.team_members for each row execute function private.ranking_reset_member_v1();
create trigger ranking_visibility_member_update_v1 after update on public.team_members for each row when(old.team_id is distinct from new.team_id or old.user_id is distinct from new.user_id or old.role is distinct from new.role) execute function private.ranking_reset_member_v1();
create function private.ranking_reset_link_v1() returns trigger language plpgsql security definer set search_path='' as $$
begin delete from public.team_ranking_consent_v1 where team_id=old.team_id and athlete_id=old.athlete_id and user_id=old.parent_user_id; return old; end $$;
create trigger ranking_visibility_link_delete_v1 after delete on public.parent_links for each row execute function private.ranking_reset_link_v1();
create trigger ranking_visibility_link_update_v1 after update on public.parent_links for each row when(old.team_id is distinct from new.team_id or old.athlete_id is distinct from new.athlete_id or old.parent_user_id is distinct from new.parent_user_id) execute function private.ranking_reset_link_v1();
create function private.ranking_reset_athlete_v1() returns trigger language plpgsql security definer set search_path='' as $$
begin delete from public.team_ranking_consent_v1 where team_id=old.team_id and athlete_id=old.id; return old; end $$;
create trigger ranking_visibility_athlete_update_v1 after update on public.athletes for each row when(old.user_id is distinct from new.user_id or old.status is distinct from new.status) execute function private.ranking_reset_athlete_v1();

-- Only aggregated fields returned; never training diary, health, notes, user ID.
-- Competition: same approved/official, finite positive and wind<=2 rule as coach
-- candidate. No historical/departed athletes or unchecked school/category.
create function private.ranking_grade_valid_v1(g text) returns boolean
language sql immutable set search_path='' as $$
 select regexp_replace(translate(coalesce(g,''),'１２３４５６','123456'),'[[:space:]]','','g') ~
 '^(小学(校)?(生|[1-6](年生?)?)?|小[1-6]|中学(校)?(生|[1-3](年生?)?)?|中[1-3]|高校(生|[1-3](年生?)?)?|高等学校([1-3](年生?)?)?|高[1-3]|大学(生|[1-6](年生?)?)?|大[1-6]|一般|社会人|マスターズ|マスターズクラス|実業団)$'
$$;
revoke all on function private.ranking_grade_valid_v1(text) from public,anon,authenticated;
create function private.ranking_read_rows_v1(t uuid,k text,d1 date,d2 date,ev text,un text,loc uuid)
returns table("position" bigint,display_name text,result_value numeric,result_unit text,grade text,category text,result_date date,total_count bigint)
language plpgsql stable security definer set search_path='' as $$
begin
 if not private.ranking_active_athlete_v1(t) or not private.ranking_enabled_v1(t,k) then raise exception 'Access denied' using errcode='42501'; end if;
 if d1 is null or d2 is null or not isfinite(d1) or not isfinite(d2) or d2-d1 not between 0 and 365 then raise exception 'Invalid dates' using errcode='22023'; end if;
 if loc is not null and (k='competition' or not exists(select 1 from public.team_locations l where l.team_id=t and l.id=loc)) then raise exception 'Invalid location' using errcode='22023'; end if;
 if k='competition' then
  if ev is null or length(ev)>120 or un is null or un not in ('seconds','meters','points') then raise exception 'Invalid event' using errcode='22023'; end if;
  return query with candidates as (
   select a.id,a.name,a.grade,a.competition_category,r.result_value,r.competition_date,
    row_number() over(partition by a.id order by case when un='seconds' then r.result_value else -r.result_value end,r.competition_date,r.id) as choice
   from public.athletes a join public.competition_records r on r.team_id=a.team_id and r.athlete_id=a.id
   where a.team_id=t and a.status='active' and private.ranking_consent_ok_v1(t,a.id,k)
    and a.competition_category in ('male','female') and private.ranking_grade_valid_v1(a.grade)
    and r.event=ev and r.result_unit=un and r.official and r.approval_status='approved'
    and r.result_value>0 and r.result_value::text not in ('NaN','Infinity','-Infinity') and isfinite(r.competition_date)
    and r.competition_date between d1 and d2 and (r.wind is null or (r.wind::text not in ('NaN','Infinity','-Infinity') and r.wind<=2))
   ), best as (select * from candidates where choice=1)
   select rank() over(order by case when un='seconds' then b.result_value else -b.result_value end),b.name,b.result_value,un,b.grade,b.competition_category,b.competition_date,count(*) over()
   from best b where (select count(*) from best)>=3 order by 1,b.name,b.id;
 else
  return query with totals as (
   select a.id,a.name,a.grade,a.competition_category,
   round(sum(case when k='distance' then l.distance_km else v.value end),2) as total
   from public.athletes a join public.training_logs l on l.team_id=a.team_id and l.athlete_id=a.id
   left join public.training_metric_values v on k<>'distance' and v.team_id=l.team_id and v.athlete_id=l.athlete_id and v.log_id=l.id and 'metric:'||v.metric_id::text=k
   where a.team_id=t and a.status='active' and private.ranking_consent_ok_v1(t,a.id,k)
    and l.log_date between d1 and d2 and (loc is null or l.location_id=loc) and (case when k='distance' then l.distance_km else v.value end)::text not in ('NaN','Infinity','-Infinity')
    and (case when k='distance' then l.distance_km else v.value end)>=0
   group by a.id,a.name,a.grade,a.competition_category
  )
  select rank() over(order by z.total desc),z.name,z.total,case when k='distance' then 'km' else (select m.unit from public.training_metric_definitions m where m.team_id=t and 'metric:'||m.id::text=k) end,
   case when private.ranking_grade_valid_v1(z.grade) then z.grade else null end,case when z.competition_category in ('male','female') then z.competition_category else null end,null::date,count(*) over()
  from totals z where z.total>0 and (select count(*) from totals tt where tt.total>0)>=3 order by 1,z.name,z.id;
 end if;
end $$;

-- Explicit grants: helpers are not callable by authenticated/anon.
revoke all on function private.ranking_active_athlete_v1(uuid),private.ranking_key_valid_v1(uuid,text),private.ranking_coach_v1(uuid),private.ranking_enabled_v1(uuid,text),private.ranking_consent_ok_v1(uuid,uuid,text),private.ranking_reset_member_v1(),private.ranking_reset_link_v1(),private.ranking_reset_athlete_v1() from public,anon,authenticated;
revoke all on function private.ranking_read_settings_v1(uuid),private.ranking_set_visibility_v1(uuid,text,boolean),private.ranking_own_consent_v1(uuid,uuid,text,boolean),private.ranking_read_rows_v1(uuid,text,date,date,text,text,uuid) from public,anon,authenticated;
grant usage on schema private to authenticated;
grant execute on function private.ranking_read_settings_v1(uuid),private.ranking_set_visibility_v1(uuid,text,boolean),private.ranking_own_consent_v1(uuid,uuid,text,boolean),private.ranking_read_rows_v1(uuid,text,date,date,text,text,uuid) to authenticated;
create function public.ranking_read_settings_v1(t uuid) returns table(ranking_key text,label text,unit text,enabled boolean)
language sql stable security invoker set search_path='' as $$select * from private.ranking_read_settings_v1(t)$$;
create function public.ranking_set_visibility_v1(t uuid,k text,v boolean) returns boolean
language sql security invoker set search_path='' as $$select private.ranking_set_visibility_v1(t,k,v)$$;
create function public.ranking_own_consent_v1(t uuid,a uuid,k text,v boolean default null) returns boolean
language sql security invoker set search_path='' as $$select private.ranking_own_consent_v1(t,a,k,v)$$;
create function public.ranking_read_rows_v1(t uuid,k text,d1 date,d2 date,ev text default null,un text default null,loc uuid default null)
returns table("position" bigint,display_name text,result_value numeric,result_unit text,grade text,category text,result_date date,total_count bigint)
language sql stable security invoker set search_path='' as $$select * from private.ranking_read_rows_v1(t,k,d1,d2,ev,un,loc)$$;
revoke all on function public.ranking_read_settings_v1(uuid),public.ranking_set_visibility_v1(uuid,text,boolean),public.ranking_own_consent_v1(uuid,uuid,text,boolean),public.ranking_read_rows_v1(uuid,text,date,date,text,text,uuid) from public,anon,authenticated;
grant execute on function public.ranking_read_settings_v1(uuid),public.ranking_set_visibility_v1(uuid,text,boolean),public.ranking_own_consent_v1(uuid,uuid,text,boolean),public.ranking_read_rows_v1(uuid,text,date,date,text,text,uuid) to authenticated;
create function private.ranking_consent_settings_v1(t uuid,a uuid)
returns table(ranking_key text,label text,unit text,enabled boolean,allowed boolean)
language plpgsql stable security definer set search_path='' as $$
begin
 if auth.uid() is null or not exists(select 1 from public.athletes x where x.team_id=t and x.id=a and x.status='active' and (
 (x.user_id=auth.uid() and private.ranking_active_athlete_v1(t)) or
 exists(select 1 from public.parent_links l join public.team_members m on m.team_id=l.team_id and m.user_id=l.parent_user_id and m.role='parent'
 where l.team_id=t and l.athlete_id=a and l.parent_user_id=auth.uid()))) then raise exception 'Access denied' using errcode='42501';end if;
 return query with kinds(k,n,u) as (select 'competition'::text,'競技記録'::text,''::text union all select 'distance','走行距離','km'
 union all select 'metric:'||m.id::text,m.label,m.unit from public.training_metric_definitions m where m.team_id=t and m.active)
 select k,n,u,s.enabled,coalesce(c.allowed,false) from kinds join public.team_ranking_visibility_v1 s on s.team_id=t and s.ranking_key=k
 left join public.team_ranking_consent_v1 c on c.team_id=t and c.athlete_id=a and c.user_id=auth.uid() and c.ranking_key=k
 where s.enabled or c.allowed order by k;
end $$;
revoke all on function private.ranking_consent_settings_v1(uuid,uuid) from public,anon,authenticated;
grant execute on function private.ranking_consent_settings_v1(uuid,uuid) to authenticated;
create function public.ranking_consent_settings_v1(t uuid,a uuid)
returns table(ranking_key text,label text,unit text,enabled boolean,allowed boolean)
language sql stable security invoker set search_path='' as $$select * from private.ranking_consent_settings_v1(t,a)$$;
revoke all on function public.ranking_consent_settings_v1(uuid,uuid) from public,anon,authenticated;
grant execute on function public.ranking_consent_settings_v1(uuid,uuid) to authenticated;
create function private.ranking_event_options_v1(t uuid,d1 date,d2 date)
returns table(event text,result_unit text)
language plpgsql stable security definer set search_path='' as $$
begin
 if not private.ranking_active_athlete_v1(t) or not private.ranking_enabled_v1(t,'competition') then raise exception 'Access denied' using errcode='42501';end if;
 if d1 is null or d2 is null or not isfinite(d1) or not isfinite(d2) or d2-d1 not between 0 and 365 then raise exception 'Invalid dates' using errcode='22023';end if;
 return query select r.event,r.result_unit from public.competition_records r join public.athletes a on a.team_id=r.team_id and a.id=r.athlete_id
 where r.team_id=t and a.status='active' and private.ranking_consent_ok_v1(t,a.id,'competition')
 and a.competition_category in ('male','female') and private.ranking_grade_valid_v1(a.grade)
 and r.result_unit in ('seconds','meters','points') and r.official and r.approval_status='approved' and r.result_value>0 and r.result_value::text not in ('NaN','Infinity','-Infinity')
 and isfinite(r.competition_date) and r.competition_date between d1 and d2
 and (r.wind is null or (r.wind::text not in ('NaN','Infinity','-Infinity') and r.wind<=2))
 group by r.event,r.result_unit having count(distinct a.id)>=3 order by r.event,r.result_unit;
end $$;
revoke all on function private.ranking_event_options_v1(uuid,date,date) from public,anon,authenticated;
grant execute on function private.ranking_event_options_v1(uuid,date,date) to authenticated;
create function public.ranking_event_options_v1(t uuid,d1 date,d2 date) returns table(event text,result_unit text)
language sql stable security invoker set search_path='' as $$select * from private.ranking_event_options_v1(t,d1,d2)$$;
revoke all on function public.ranking_event_options_v1(uuid,date,date) from public,anon,authenticated;
grant execute on function public.ranking_event_options_v1(uuid,date,date) to authenticated;
-- Cutover guard. Exact known old RPCs must no longer be callable by app
-- roles, otherwise an old app can bypass the new coach visibility toggle.
-- Unknown overloads must be reviewed instead of guessed.
do $$
declare f record;
begin
 for f in select p.oid::regprocedure as signature, n.nspname as ns,
 pg_get_function_identity_arguments(p.oid) as args
 from pg_proc p join pg_namespace n on n.oid=p.pronamespace
 where n.nspname in ('public','private') and p.proname='shared_distance_ranking'
 loop
  if f.signature::text not in ('shared_distance_ranking(uuid,date,date,text,text,uuid)','public.shared_distance_ranking(uuid,date,date,text,text,uuid)','private.shared_distance_ranking(uuid,date,date,text,text,uuid)') then
   raise exception 'Unexpected legacy ranking overload; inspect before deployment';
  end if;
  execute format('revoke all on function %s from public,anon,authenticated',f.signature);
 end loop;
end $$;
commit;
-- RELEASE GATE: apply only together with verified app cutover, after a schema-only
-- inventory confirms any legacy API/grants and a restorable backup. Existing data
-- and functions remain, but obsolete client access is revoked atomically.
