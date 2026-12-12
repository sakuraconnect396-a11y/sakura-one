begin;
create function public.school_activity_report_047(t uuid,fiscal_year integer) returns jsonb
language plpgsql stable security definer set search_path='' as $$
declare start_day date; next_year date; result jsonb;
begin
 if t is null or not coalesce(public.is_team_coach(t) and exists(
  select 1 from public.training_team_settings s where s.team_id=t and s.team_kind in ('elementary_school','middle_school','high_school')
 ),false) then raise exception 'School report access denied' using errcode='42501';end if;
 if fiscal_year is null or fiscal_year not between 2000 and 2200 then raise exception 'Invalid fiscal year' using errcode='22023';end if;
 start_day:=make_date(fiscal_year,4,1);next_year:=make_date(fiscal_year+1,4,1);
 with event_days as (
  select d::date as day,e.calendar_closure as closure,
   case when not e.calendar_closure and e.end_time>e.start_time
    then numrange(extract(epoch from e.start_time),extract(epoch from e.end_time),'[)') end as slot
  from public.team_events e
  cross join lateral generate_series(greatest(e.event_date,start_day)::timestamp,
    least(coalesce(e.end_date,e.event_date),next_year-1)::timestamp,interval '1 day') d
  where e.team_id=t and not e.cancelled and e.event_date<next_year
    and coalesce(e.end_date,e.event_date)>=start_day and
    (e.calendar_closure or e.event_type in ('practice','competition','camp','makeup'))
 ), per_day as (
  select day,bool_or(closure) as rest,bool_or(not closure) as activity,
   count(*) filter(where not closure and slot is null) as unspecified,range_agg(slot) as slots
  from event_days group by day
 ), monthly as (
  select date_trunc('month',day::timestamp)::date as month,
   count(*) filter(where activity) as activity_days,
   count(*) filter(where rest and not activity) as rest_days,
   count(*) filter(where rest and activity) as conflicts,
   sum(unspecified)::integer as unspecified_entries,
   round(sum(coalesce((select sum(upper(r)-lower(r)) from unnest(slots) r),0))/60,1) as planned_minutes
  from per_day group by 1
 )
 select coalesce(jsonb_agg(to_jsonb(monthly) order by month),'[]'::jsonb) into result from monthly;
 return result;
end $$;
revoke all on function public.school_activity_report_047(uuid,integer) from public,anon,authenticated;
grant execute on function public.school_activity_report_047(uuid,integer) to authenticated;
commit;
