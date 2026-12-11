-- Draft, not deployed. Depends on training_ranking_preferences.sql, athlete_competition_category.sql, team_locations.sql. Replace old draft signature before first deployment; do not deploy both overloads. Uses current school/category provisionally; period attribution and inference protections need review. Groups under three suppressed, but this does not guarantee anonymity.
-- Conservative consent: every currently linked athlete/guardian must opt in.
begin;
create schema if not exists private;
create function private.shared_distance_ranking(p_team uuid,p_from date,p_to date,p_school text,p_category text,p_location uuid)
returns table(rank bigint,display_name text,distance_km numeric)
language plpgsql security definer set search_path='' as $$
begin
 if auth.uid() is null or not public.is_team_member(p_team) then raise exception 'Not authorized' using errcode='42501'; end if;
 if p_from is null or p_to is null or p_to<p_from or p_to-p_from>365 then raise exception 'Invalid date range'; end if;
 if p_school is null or p_school not in ('all','elementary','junior','senior') or p_category is null or p_category not in ('all','male','female') then raise exception 'Invalid category'; end if;
 if p_location is not null and not exists(select 1 from public.team_locations tl where tl.team_id=p_team and tl.id=p_location) then raise exception 'Invalid location'; end if;
 return query
 with eligible as (
 select a.id,a.name,consent.visibility
 from public.athletes a
 cross join lateral (
 select min(case coalesce(p.visibility,'excluded') when 'named' then 2 when 'anonymous' then 1 else 0 end) as visibility
 from public.team_members m
 left join public.training_ranking_preferences p on p.team_id=m.team_id and p.athlete_id=a.id and p.user_id=m.user_id
 where m.team_id=a.team_id and ((m.role='athlete' and m.user_id=a.user_id) or (m.role='parent' and exists(select 1 from public.parent_links l where l.team_id=a.team_id and l.athlete_id=a.id and l.parent_user_id=m.user_id)))
 ) consent
 where a.team_id=p_team and a.status='active' and consent.visibility>0
 and (p_category='all' or a.competition_category=p_category)
 and (p_school='all' or p_school=case
  when regexp_replace(translate(coalesce(a.grade,''),'１２３４５６','123456'),'[[:space:]]','','g') ~ '^(小学(校)?(生|[1-6](年生?)?)?|小[1-6])
 ), totals as (
 select e.id,e.name,e.visibility,round(sum(l.distance_km),2) as total
 from eligible e join public.training_logs l on l.team_id=p_team and l.athlete_id=e.id
 where l.log_date between p_from and p_to and l.distance_km is not null and (p_location is null or l.location_id=p_location)
 group by e.id,e.name,e.visibility having sum(l.distance_km)>0
 )
 select rank() over(order by t.total desc),case when t.visibility=2 then t.name else '匿名' end,t.total
 from totals t where (select count(*) from totals)>=3 order by t.total desc,case when t.visibility=2 then t.name else '匿名' end;
end $$;
revoke all on function private.shared_distance_ranking(uuid,date,date,text,text,uuid) from public,anon,authenticated;
grant usage on schema private to authenticated;
grant execute on function private.shared_distance_ranking(uuid,date,date,text,text,uuid) to authenticated;
create function public.shared_distance_ranking(p_team uuid,p_from date,p_to date,p_school text,p_category text,p_location uuid)
returns table(rank bigint,display_name text,distance_km numeric)
language sql security invoker set search_path='' as $$ select * from private.shared_distance_ranking(p_team,p_from,p_to,p_school,p_category,p_location) $$;
revoke all on function public.shared_distance_ranking(uuid,date,date,text,text,uuid) from public,anon,authenticated;
grant execute on function public.shared_distance_ranking(uuid,date,date,text,text,uuid) to authenticated;
commit;
-- Release blockers: verify membership revocation, consent semantics, private schema exposure,
-- inference via small groups/date differencing, canonical distance source and location model.
 then 'elementary'
  when regexp_replace(translate(coalesce(a.grade,''),'１２３４５６','123456'),'[[:space:]]','','g') ~ '^(中学(校)?(生|[1-3](年生?)?)?|中[1-3])
 ), totals as (
 select e.id,e.name,e.visibility,round(sum(l.distance_km),2) as total
 from eligible e join public.training_logs l on l.team_id=p_team and l.athlete_id=e.id
 where l.log_date between p_from and p_to and l.distance_km is not null
 group by e.id,e.name,e.visibility having sum(l.distance_km)>0
 )
 select rank() over(order by t.total desc),case when t.visibility=2 then t.name else '匿名' end,t.total
 from totals t order by t.total desc,case when t.visibility=2 then t.name else '匿名' end;
end $$;
revoke all on function private.shared_distance_ranking(uuid,date,date,text,text,uuid) from public,anon,authenticated;
grant usage on schema private to authenticated;
grant execute on function private.shared_distance_ranking(uuid,date,date,text,text,uuid) to authenticated;
create function public.shared_distance_ranking(p_team uuid,p_from date,p_to date,p_school text,p_category text,p_location uuid)
returns table(rank bigint,display_name text,distance_km numeric)
language sql security invoker set search_path='' as $$ select * from private.shared_distance_ranking(p_team,p_from,p_to,p_school,p_category,p_location) $$;
revoke all on function public.shared_distance_ranking(uuid,date,date,text,text,uuid) from public,anon,authenticated;
grant execute on function public.shared_distance_ranking(uuid,date,date,text,text,uuid) to authenticated;
commit;
-- Release blockers: verify membership revocation, consent semantics, private schema exposure,
-- inference via small groups/date differencing, canonical distance source and location model.
 then 'junior'
  when regexp_replace(translate(coalesce(a.grade,''),'１２３４５６','123456'),'[[:space:]]','','g') ~ '^(高校(生|[1-3](年生?)?)?|高等学校([1-3](年生?)?)?|高[1-3])
 ), totals as (
 select e.id,e.name,e.visibility,round(sum(l.distance_km),2) as total
 from eligible e join public.training_logs l on l.team_id=p_team and l.athlete_id=e.id
 where l.log_date between p_from and p_to and l.distance_km is not null
 group by e.id,e.name,e.visibility having sum(l.distance_km)>0
 )
 select rank() over(order by t.total desc),case when t.visibility=2 then t.name else '匿名' end,t.total
 from totals t order by t.total desc,case when t.visibility=2 then t.name else '匿名' end;
end $$;
revoke all on function private.shared_distance_ranking(uuid,date,date,text,text,uuid) from public,anon,authenticated;
grant usage on schema private to authenticated;
grant execute on function private.shared_distance_ranking(uuid,date,date,text,text,uuid) to authenticated;
create function public.shared_distance_ranking(p_team uuid,p_from date,p_to date,p_school text,p_category text,p_location uuid)
returns table(rank bigint,display_name text,distance_km numeric)
language sql security invoker set search_path='' as $$ select * from private.shared_distance_ranking(p_team,p_from,p_to,p_school,p_category,p_location) $$;
revoke all on function public.shared_distance_ranking(uuid,date,date,text,text,uuid) from public,anon,authenticated;
grant execute on function public.shared_distance_ranking(uuid,date,date,text,text,uuid) to authenticated;
commit;
-- Release blockers: verify membership revocation, consent semantics, private schema exposure,
-- inference via small groups/date differencing, canonical distance source and location model.
 then 'senior'
  else null end)
 ), totals as (
 select e.id,e.name,e.visibility,round(sum(l.distance_km),2) as total
 from eligible e join public.training_logs l on l.team_id=p_team and l.athlete_id=e.id
 where l.log_date between p_from and p_to and l.distance_km is not null
 group by e.id,e.name,e.visibility having sum(l.distance_km)>0
 )
 select rank() over(order by t.total desc),case when t.visibility=2 then t.name else '匿名' end,t.total
 from totals t order by t.total desc,case when t.visibility=2 then t.name else '匿名' end;
end $$;
revoke all on function private.shared_distance_ranking(uuid,date,date,text,text,uuid) from public,anon,authenticated;
grant usage on schema private to authenticated;
grant execute on function private.shared_distance_ranking(uuid,date,date,text,text,uuid) to authenticated;
create function public.shared_distance_ranking(p_team uuid,p_from date,p_to date,p_school text,p_category text,p_location uuid)
returns table(rank bigint,display_name text,distance_km numeric)
language sql security invoker set search_path='' as $$ select * from private.shared_distance_ranking(p_team,p_from,p_to,p_school,p_category,p_location) $$;
revoke all on function public.shared_distance_ranking(uuid,date,date,text,text,uuid) from public,anon,authenticated;
grant execute on function public.shared_distance_ranking(uuid,date,date,text,text,uuid) to authenticated;
commit;
-- Release blockers: verify membership revocation, consent semantics, private schema exposure,
-- inference via small groups/date differencing, canonical distance source and location model.
