-- REVIEW CANDIDATE ONLY: target-specific catalog and independent restoration required.
-- Non-mutating migration of definitions: NO existing settings/consent/history row writes.
-- Default visibility for competition/distance is scoped to enrolled athletes;
-- private.ranking_consent_ok_v1 remains unchanged (explicit athlete and linked parent).
begin;
set local lock_timeout='3s';
set local statement_timeout='30s';
-- Exact known beta261 catalog definitions; reject drift/partial installation.
do $guard$
begin
 if md5(pg_get_functiondef('private.ranking_enabled_v1(uuid,text)'::regprocedure)) <> '03bc4a5a7784bf39f17877bd0b0be08e'
 or md5(pg_get_functiondef('private.ranking_read_settings_v1(uuid)'::regprocedure)) <> 'be7217254846d27b4bc927d3f6f9658e'
 or md5(pg_get_functiondef('private.ranking_own_consent_v1(uuid,uuid,text,boolean)'::regprocedure)) <> 'bea2c8cef98852ff63d4b2c2f1527fa8'
 or md5(pg_get_functiondef('private.ranking_consent_settings_v1(uuid,uuid)'::regprocedure)) <> 'c2ba26729b6c98e2fb23e04f28e0f8c4'
 or md5(pg_get_functiondef('private.ranking_consent_ok_v1(uuid,uuid,text)'::regprocedure)) <> '5c424013dc1079de35d6cc233f76eb90'
 or to_regprocedure('public.ranking_own_choice_v2(uuid,uuid,text,boolean,boolean)') is not null
 or to_regprocedure('private.ranking_own_choice_v2(uuid,uuid,text,boolean,boolean)') is not null
 then raise exception 'Ranking default baseline mismatch'; end if;
end $guard$;

create or replace function private.ranking_enabled_v1(t uuid,k text) returns boolean
language sql stable security definer set search_path='' as $$
 select private.ranking_key_valid_v1(t,k) and coalesce((select s.enabled from public.team_ranking_visibility_v1 s where s.team_id=t and s.ranking_key=k),k in ('competition','distance'))
$$;

create or replace function private.ranking_read_settings_v1(t uuid)
returns table(ranking_key text,label text,unit text,enabled boolean)
language plpgsql stable security definer set search_path='' as $$
begin
 if not private.ranking_coach_v1(t) and not private.ranking_active_athlete_v1(t) then
  raise exception 'Access denied' using errcode='42501'; end if;
 return query
 with kinds(k,n,u) as (
 select 'competition'::text,'競技記録'::text,''::text union all select 'distance','走行距離','km'
 union all select 'metric:'||m.id::text,m.label,m.unit from public.training_metric_definitions m where m.team_id=t and m.active)
 select k,n,u,coalesce(s.enabled,k in ('competition','distance')) from kinds left join public.team_ranking_visibility_v1 s on s.team_id=t and s.ranking_key=k
 where private.ranking_coach_v1(t) or coalesce(s.enabled,k in ('competition','distance')) order by k;
end $$;

create or replace function private.ranking_own_consent_v1(t uuid,a uuid,k text,v boolean default null) returns boolean
language plpgsql security definer set search_path='' as $$
declare allowed_now boolean; team_enabled boolean;
begin
 if auth.uid() is null or not exists(select 1 from public.athletes x where x.team_id=t and x.id=a and x.status='active' and (
  (x.user_id=auth.uid() and private.ranking_active_athlete_v1(t)) or
  exists(select 1 from public.parent_links l join public.team_members m on m.team_id=l.team_id and m.user_id=l.parent_user_id and m.role='parent'
    where l.team_id=t and l.athlete_id=a and l.parent_user_id=auth.uid()))) then raise exception 'Access denied' using errcode='42501'; end if;
 if not private.ranking_key_valid_v1(t,k) then raise exception 'Invalid selection' using errcode='22023'; end if;
 if v is not null then
  -- Only missing competition/distance settings default to enabled. Materialize
  -- on explicit submission, never on read; do not overwrite a coach's setting.
  if k in ('competition','distance') then
   insert into public.team_ranking_visibility_v1(team_id,ranking_key,enabled) values(t,k,true)
   on conflict(team_id,ranking_key) do nothing;
  end if;
  select s.enabled into team_enabled from public.team_ranking_visibility_v1 s where s.team_id=t and s.ranking_key=k for update;
  -- Explicit disable remains authoritative. A revocation is always permitted.
  if v and not coalesce(team_enabled,false) then raise exception 'Ranking not enabled' using errcode='42501'; end if;
  if team_enabled is null then return false; end if;
  -- Lock and recheck current participant/link on write, including queued requests.
  perform 1 from public.athletes x where x.team_id=t and x.id=a and x.status='active' for share;
  if not found then raise exception 'Access denied' using errcode='42501'; end if;
  if exists(select 1 from public.athletes x where x.team_id=t and x.id=a and x.user_id=auth.uid()) then
   perform 1 from public.team_members m where m.team_id=t and m.user_id=auth.uid() and m.role='athlete' for share;
  else
   perform 1 from public.parent_links l join public.team_members m on m.team_id=l.team_id and m.user_id=l.parent_user_id and m.role='parent'
   where l.team_id=t and l.athlete_id=a and l.parent_user_id=auth.uid() for share of l,m;
  end if;
  if not found then raise exception 'Access denied' using errcode='42501'; end if;
  insert into public.team_ranking_consent_v1(team_id,athlete_id,user_id,ranking_key,allowed) values(t,a,auth.uid(),k,v)
  on conflict(team_id,athlete_id,user_id,ranking_key) do update set allowed=excluded.allowed;
 end if;
 select c.allowed into allowed_now from public.team_ranking_consent_v1 c where c.team_id=t and c.athlete_id=a and c.user_id=auth.uid() and c.ranking_key=k;
 return coalesce(allowed_now,false);
end $$;

create or replace function private.ranking_consent_settings_v1(t uuid,a uuid)
returns table(ranking_key text,label text,unit text,enabled boolean,allowed boolean)
language plpgsql stable security definer set search_path='' as $$
begin
 if auth.uid() is null or not exists(select 1 from public.athletes x where x.team_id=t and x.id=a and x.status='active' and (
 (x.user_id=auth.uid() and private.ranking_active_athlete_v1(t)) or
 exists(select 1 from public.parent_links l join public.team_members m on m.team_id=l.team_id and m.user_id=l.parent_user_id and m.role='parent'
 where l.team_id=t and l.athlete_id=a and l.parent_user_id=auth.uid()))) then raise exception 'Access denied' using errcode='42501';end if;
 return query with kinds(k,n,u) as (select 'competition'::text,'競技記録'::text,''::text union all select 'distance','走行距離','km'
 union all select 'metric:'||m.id::text,m.label,m.unit from public.training_metric_definitions m where m.team_id=t and m.active)
 select k,n,u,coalesce(s.enabled,k in ('competition','distance')),coalesce(c.allowed,false) from kinds left join public.team_ranking_visibility_v1 s on s.team_id=t and s.ranking_key=k
 left join public.team_ranking_consent_v1 c on c.team_id=t and c.athlete_id=a and c.user_id=auth.uid() and c.ranking_key=k
 where coalesce(s.enabled,k in ('competition','distance')) or c.allowed order by k;
end $$;
-- Distinguish never chosen from explicit false. v=NULL is read-only, expected=NULL
-- means no prior decision; compare at the server while holding the same scope lock.
create function private.ranking_own_choice_v2(t uuid,a uuid,k text,v boolean default null,expected boolean default null)
returns jsonb language plpgsql security definer set search_path='' as $$
declare chosen boolean; team_enabled boolean;
begin
 if k is null or k not in ('competition','distance') then raise exception 'Invalid selection' using errcode='22023';end if;
 perform private.ranking_own_consent_v1(t,a,k,null);
 if v is not null then
  insert into public.team_ranking_visibility_v1(team_id,ranking_key,enabled) values(t,k,true)
   on conflict(team_id,ranking_key) do nothing;
  select s.enabled into team_enabled from public.team_ranking_visibility_v1 s where s.team_id=t and s.ranking_key=k for update;
  select c.allowed into chosen from public.team_ranking_consent_v1 c where c.team_id=t and c.athlete_id=a and c.user_id=auth.uid() and c.ranking_key=k;
  if chosen is distinct from expected then raise exception 'Choice changed' using errcode='40001';end if;
  perform private.ranking_own_consent_v1(t,a,k,v);
 end if;
 select c.allowed into chosen from public.team_ranking_consent_v1 c where c.team_id=t and c.athlete_id=a and c.user_id=auth.uid() and c.ranking_key=k;
 return jsonb_build_object('decided',chosen is not null,'allowed',coalesce(chosen,false),'enabled',private.ranking_enabled_v1(t,k));
end $$;
revoke all on function private.ranking_own_choice_v2(uuid,uuid,text,boolean,boolean) from public,anon,authenticated;
grant execute on function private.ranking_own_choice_v2(uuid,uuid,text,boolean,boolean) to authenticated;
create function public.ranking_own_choice_v2(t uuid,a uuid,k text,v boolean default null,expected boolean default null)
returns jsonb language sql security invoker set search_path='' as $$select private.ranking_own_choice_v2(t,a,k,v,expected)$$;
revoke all on function public.ranking_own_choice_v2(uuid,uuid,text,boolean,boolean) from public,anon,authenticated;
grant execute on function public.ranking_own_choice_v2(uuid,uuid,text,boolean,boolean) to authenticated;
-- Preserve all old grants, direct-table denials and exact data-consent predicate.
-- Default review script is not a production migration; COMMIT only in disposable tests.
rollback;
