-- Additive read-only aggregate: does not change existing team rows, RLS, or billing.
begin;
create schema sakura_home_week_v1;
revoke all on schema sakura_home_week_v1 from public, anon, authenticated;
grant usage on schema sakura_home_week_v1 to authenticated;

create function sakura_home_week_v1.practice_counts(p_team_id uuid,p_first_day date)
returns jsonb language plpgsql stable security definer set search_path = '' as $$
declare result jsonb;
begin
 if auth.uid() is null or not coalesce(public.is_team_coach(p_team_id),false) then
  raise exception 'Access denied' using errcode='42501';
 end if;
 if p_first_day is null or p_first_day < date '2000-01-01' or p_first_day > date '2099-12-01' then
  raise exception 'Invalid first day' using errcode='22023';
 end if;
 with site_days as (
   select l.id as site_id,p_first_day+n as practice_date,
          (1<<extract(dow from p_first_day+n)::int) as weekday_bit
   from public.team_locations l cross join generate_series(0,30) n
   where l.team_id=p_team_id and l.is_active is true
     and (l.practice_days & (1<<extract(dow from p_first_day+n)::int))<>0
     and not exists(select 1 from public.team_events e
       where e.team_id=p_team_id and e.calendar_closure is true and not e.cancelled
         and (e.calendar_location_id is null or e.calendar_location_id=l.id)
         and p_first_day+n between e.event_date and coalesce(e.end_date,e.event_date))
 ), eligible as (
   select distinct sd.site_id,sd.practice_date,a.id as athlete_id
   from site_days sd
   join public.athlete_locations al on al.team_id=p_team_id and al.location_id=sd.site_id
   join public.athletes a on a.team_id=al.team_id and a.id=al.athlete_id and a.status='active'
   join public.practice_week_090 w on w.team_id=a.team_id and w.athlete_id=a.id
      and (w.days & sd.weekday_bit)<>0
 ), scoped as (
   select e.*,count(*) over(partition by e.practice_date,e.athlete_id) as matching_sites,
   exists(select 1 from public.practice_absence_090 x where x.team_id=p_team_id
    and x.athlete_id=e.athlete_id and x.practice_date=e.practice_date) as absent
   from eligible e
 ), counts as (
   select sd.site_id,sd.practice_date,
     count(s.athlete_id) filter(where s.matching_sites=1 and not s.absent)::integer as attending_count,
     count(s.athlete_id) filter(where s.matching_sites=1 and s.absent)::integer as absent_count,
     count(s.athlete_id) filter(where s.matching_sites>1)::integer as ambiguous_count
   from site_days sd left join scoped s using(site_id,practice_date)
   group by sd.site_id,sd.practice_date
 )
 select coalesce(jsonb_agg(jsonb_build_object('site_id',site_id,'practice_date',practice_date,
  'attending_count',attending_count,'absent_count',absent_count,'ambiguous_count',ambiguous_count)
  order by practice_date,site_id),'[]'::jsonb) into result from counts;
 return result;
end;
$$;
revoke all on function sakura_home_week_v1.practice_counts(uuid,date) from public,anon,authenticated;
grant execute on function sakura_home_week_v1.practice_counts(uuid,date) to authenticated;

create function public.coach_regular_practice_counts_v1(p_team_id uuid,p_first_day date)
returns jsonb language sql stable security invoker set search_path = '' as $$
 select sakura_home_week_v1.practice_counts(p_team_id,p_first_day)
$$;
revoke all on function public.coach_regular_practice_counts_v1(uuid,date) from public,anon,authenticated;
grant execute on function public.coach_regular_practice_counts_v1(uuid,date) to authenticated;
commit;
