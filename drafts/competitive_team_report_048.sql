begin;
create function public.competitive_team_report_048(t uuid,fiscal_year integer) returns jsonb
language plpgsql stable security definer set search_path='' as $$
declare start_day date; next_year date; totals jsonb; best jsonb;
begin
 if t is null or not coalesce(public.is_team_coach(t) and exists(
  select 1 from public.training_team_settings s where s.team_id=t and s.team_kind in ('university','company')
 ),false) then raise exception 'Competitive report access denied' using errcode='42501';end if;
 if fiscal_year is null or fiscal_year not between 2000 and 2200 then raise exception 'Invalid fiscal year' using errcode='22023';end if;
 start_day:=make_date(fiscal_year,4,1);next_year:=make_date(fiscal_year+1,4,1);
 select jsonb_build_object('results',count(*),'athletes',count(distinct r.athlete_id),
  'meet_days',count(distinct (r.competition_date,r.competition_name)))
 into totals from public.competition_records r join public.athletes a on (r.team_id,r.athlete_id)=(a.team_id,a.id)
 where r.team_id=t and a.status='active' and r.official and r.approval_status='approved'
  and r.competition_date>=start_day and r.competition_date<next_year;
 select coalesce(jsonb_agg(to_jsonb(b) order by b.category,b.event,b.unit),'[]'::jsonb) into best from (
  select a.competition_category category,r.event,r.result_unit unit,
   case when r.result_unit='seconds' then min(r.result_value) else max(r.result_value) end result
  from public.competition_records r join public.athletes a on (r.team_id,r.athlete_id)=(a.team_id,a.id)
  where r.team_id=t and a.status='active' and a.competition_category in ('male','female')
    and r.official and r.approval_status='approved' and r.result_value>0
  group by 1,2,3
 ) b;
 return jsonb_build_object('annual',totals,'best',best);
end $$;
revoke all on function public.competitive_team_report_048(uuid,integer) from public,anon,authenticated;
grant execute on function public.competitive_team_report_048(uuid,integer) to authenticated;
commit;
