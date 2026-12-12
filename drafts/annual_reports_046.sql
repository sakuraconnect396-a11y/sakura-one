begin;
create function public.team_annual_report_046(t uuid,fiscal_year integer) returns jsonb
language plpgsql stable security definer set search_path='' as $$
declare starts_on date; ends_on date; team_name text; activity jsonb;
begin
 if t is null or not coalesce(public.is_team_coach(t),false) then
  raise exception 'Team report access denied' using errcode='42501';
 end if;
 if fiscal_year is null or fiscal_year not between 2000 and 2200 then
  raise exception 'Invalid fiscal year' using errcode='22023';
 end if;
 starts_on:=make_date(fiscal_year,4,1);
 ends_on:=make_date(fiscal_year+1,4,1);
 select name into team_name from public.teams where id=t;
 select coalesce(jsonb_agg(to_jsonb(r) order by r.month,r.kind),'[]'::jsonb) into activity from (
  select date_trunc('month',event_date::timestamp)::date as month,
    case when calendar_closure then 'closure' else event_type end as kind,count(*) as total
  from public.team_events
  where team_id=t and not cancelled and event_date>=starts_on and event_date<ends_on
  group by 1,2
 ) r;
 return jsonb_build_object('team_name',team_name,'activity',activity);
end $$;
revoke all on function public.team_annual_report_046(uuid,integer) from public,anon,authenticated;
grant execute on function public.team_annual_report_046(uuid,integer) to authenticated;
commit;
