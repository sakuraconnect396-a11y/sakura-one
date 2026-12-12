begin;
lock table public.athletes in share row exclusive mode;

create table private.club_membership_clock_043 (
 singleton boolean primary key check(singleton),
 started_at timestamptz not null
);
insert into private.club_membership_clock_043 values(true,clock_timestamp());

create table private.club_membership_history_043 (
 revision bigint generated always as identity primary key,
 team_id uuid not null,
 athlete_id uuid not null,
 recorded_at timestamptz not null,
 status text not null
);
create index club_membership_history_lookup_043
 on private.club_membership_history_043(team_id,athlete_id,recorded_at desc,revision desc);
alter table private.club_membership_history_043 enable row level security;
alter table private.club_membership_clock_043 enable row level security;
revoke all on private.club_membership_history_043,private.club_membership_clock_043 from public,anon,authenticated;
insert into private.club_membership_history_043(team_id,athlete_id,recorded_at,status)
select a.team_id,a.id,c.started_at,a.status from public.athletes a cross join private.club_membership_clock_043 c;

create function private.track_club_membership_043() returns trigger
language plpgsql security definer set search_path='' as $$
begin
 if tg_op='DELETE' or (tg_op='UPDATE' and (old.team_id,old.id) is distinct from (new.team_id,new.id)) then
  insert into private.club_membership_history_043(team_id,athlete_id,recorded_at,status)
  values(old.team_id,old.id,clock_timestamp(),'removed');
 end if;
 if tg_op='INSERT' or (tg_op='UPDATE' and (old.team_id,old.id,old.status) is distinct from (new.team_id,new.id,new.status)) then
  insert into private.club_membership_history_043(team_id,athlete_id,recorded_at,status)
  values(new.team_id,new.id,clock_timestamp(),new.status);
 end if;
 return null;
end $$;
revoke all on function private.track_club_membership_043() from public,anon,authenticated;
create trigger track_club_membership_043 after insert or update or delete on public.athletes
for each row execute function private.track_club_membership_043();

create function public.club_analytics_043(t uuid) returns jsonb
language plpgsql security definer set search_path='' as $$
declare start_time timestamptz; cutoff timestamptz:=statement_timestamp()-interval '30 days';
        member_counts jsonb; referrals jsonb; cohort jsonb; forecast numeric;
        current_month date:=date_trunc('month',now() at time zone 'Asia/Tokyo')::date;
begin
 if not coalesce(public.is_team_coach(t) and private.trial_club_042(t),false) then
  raise exception 'Forbidden' using errcode='42501';
 end if;
 select started_at into start_time from private.club_membership_clock_043;
 select jsonb_build_object('active',count(*) filter(where status='active'),
  'paused',count(*) filter(where status='paused'),'graduated',count(*) filter(where status='graduated'),
  'withdrawn',count(*) filter(where status='withdrawn')) into member_counts from public.athletes where team_id=t;
 select coalesce(jsonb_agg(to_jsonb(r) order by r.source),'[]'::jsonb) into referrals from (
  select coalesce(source,'unknown') source,count(*) applied,count(*) filter(where status='joined') joined
  from public.club_trial_applications_042 where team_id=t and submitted_at>=cutoff group by 1
 ) r;
 if cutoff>=start_time then
  with previous as (
   select distinct on(athlete_id) athlete_id,status from private.club_membership_history_043
   where team_id=t and recorded_at<=cutoff order by athlete_id,recorded_at desc,revision desc
  ) select jsonb_build_object('size',count(*),
   'retained',count(*) filter(where a.status in ('active','paused')),
   'withdrawn',count(*) filter(where a.status='withdrawn'))
  into cohort from previous p left join public.athletes a on a.team_id=t and a.id=p.athlete_id
  where p.status in ('active','paused');
 end if;
 if private.club_finance_access_041(t) then
  select case when count(distinct billing_month)=3 then round(sum(amount)::numeric/3) end into forecast
  from public.monthly_fees where team_id=t and billing_month>=current_month-interval '3 months'
   and billing_month<current_month and payment_status in ('paid','unpaid');
 end if;
 return jsonb_build_object('members',member_counts,'sources',referrals,'cohort',cohort,'monthly_fee_estimate',forecast);
end $$;
revoke all on function public.club_analytics_043(uuid) from public,anon,authenticated;
grant execute on function public.club_analytics_043(uuid) to authenticated;
commit;
