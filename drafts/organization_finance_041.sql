begin;

create table public.organization_modules_041 (
 team_id uuid primary key references public.teams(id),
 club_finance boolean not null default false
);
alter table public.organization_modules_041 enable row level security;
revoke all on public.organization_modules_041 from public,anon,authenticated;
grant select,insert,update(club_finance) on public.organization_modules_041 to authenticated;
create policy organization_modules_coach_041 on public.organization_modules_041 for all to authenticated
 using(public.is_team_coach(team_id))
 with check(public.is_team_coach(team_id) and (not club_finance or
  coalesce((select s.team_kind from public.training_team_settings s where s.team_id=organization_modules_041.team_id),'club')='club'));

create function private.club_finance_access_041(t uuid) returns boolean
language sql stable security definer set search_path='' as $$
 select public.is_team_coach(t) and exists(
  select 1 from public.organization_modules_041 m left join public.training_team_settings s on s.team_id=m.team_id
  where m.team_id=t and m.club_finance and coalesce(s.team_kind,'club')='club')
$$;
revoke all on function private.club_finance_access_041(uuid) from public,anon,authenticated;
grant execute on function private.club_finance_access_041(uuid) to authenticated;

create table public.club_expense_rules_041 (
 id uuid primary key default gen_random_uuid(),team_id uuid not null references public.teams(id),
 title text not null check(length(btrim(title)) between 1 and 120),
 amount integer not null check(amount between 1 and 1000000000),
 from_month date not null check(extract(day from from_month)=1),
 to_month date check(extract(day from to_month)=1 and to_month>=from_month),
 location_id uuid,course text check(length(course)<=100),
 unique(team_id,id),
 foreign key(team_id,location_id) references public.team_locations(team_id,id)
);
create table public.club_cash_entries_041 (
 id uuid primary key default gen_random_uuid(),team_id uuid not null references public.teams(id),
 kind text not null check(kind in ('income','expense')),
 title text not null check(length(btrim(title)) between 1 and 120),
 amount integer not null check(amount between 1 and 1000000000), occurred_on date not null,
 location_id uuid, course text check(length(course)<=100),
 rule_id uuid, voided boolean not null default false,
 created_at timestamptz not null default now(),
 foreign key(team_id,location_id) references public.team_locations(team_id,id),
 foreign key(team_id,rule_id) references public.club_expense_rules_041(team_id,id),
 check(rule_id is null or (kind='expense' and extract(day from occurred_on)=1)),
 unique(team_id,rule_id,occurred_on)
);
create index club_cash_entries_date_041 on public.club_cash_entries_041(team_id,occurred_on);

alter table public.club_expense_rules_041 enable row level security;
alter table public.club_cash_entries_041 enable row level security;
revoke all on public.club_expense_rules_041,public.club_cash_entries_041 from public,anon,authenticated;
grant select on public.club_expense_rules_041,public.club_cash_entries_041 to authenticated;
grant insert(team_id,title,amount,from_month,to_month,location_id,course),update(to_month) on public.club_expense_rules_041 to authenticated;
grant insert(team_id,kind,title,amount,occurred_on,location_id,course),update(voided) on public.club_cash_entries_041 to authenticated;

create policy club_rules_041 on public.club_expense_rules_041 for all to authenticated
 using(private.club_finance_access_041(team_id)) with check(private.club_finance_access_041(team_id));
create policy club_entries_041 on public.club_cash_entries_041 for all to authenticated
 using(private.club_finance_access_041(team_id)) with check(private.club_finance_access_041(team_id));

create function public.register_club_fixed_expenses_041(t uuid,fiscal_year int) returns int
language plpgsql security definer set search_path='' as $$
declare written int;
begin
 if t is null or not private.club_finance_access_041(t) then raise exception 'Club finance access denied' using errcode='42501';end if;
 if fiscal_year is null or fiscal_year not between 2000 and 2200 then raise exception 'Invalid fiscal year' using errcode='22023';end if;
 insert into public.club_cash_entries_041(team_id,kind,title,amount,occurred_on,location_id,course,rule_id)
 select t,'expense',r.title,r.amount,m.month::date,r.location_id,r.course,r.id
 from public.club_expense_rules_041 r cross join lateral pg_catalog.generate_series(
  greatest(r.from_month,make_date(fiscal_year,4,1))::timestamp,
  least(coalesce(r.to_month,make_date(fiscal_year+1,3,1)),make_date(fiscal_year+1,3,1),date_trunc('month',now() at time zone 'Asia/Tokyo')::date)::timestamp,
  interval '1 month') m(month)
 where r.team_id=t
 on conflict(team_id,rule_id,occurred_on) do nothing;
 get diagnostics written=row_count;
 return written;
end $$;
revoke all on function public.register_club_fixed_expenses_041(uuid,int) from public,anon,authenticated;
grant execute on function public.register_club_fixed_expenses_041(uuid,int) to authenticated;

-- Invoice period and cash receipt period are deliberately separate.
-- No join with athlete_locations: a free-course invoice is counted once.
create function public.club_finance_rows_041(t uuid,fiscal_year int) returns table(
 month date, site text, course text, billed bigint, settled bigint, pending bigint, cash_fees bigint, other_income bigint, expense bigint
) language plpgsql stable security invoker set search_path='' as $$
declare start_date date; end_date date;
begin
 if t is null or not private.club_finance_access_041(t) then raise exception 'Club finance access denied' using errcode='42501';end if;
 if fiscal_year is null or fiscal_year not between 2000 and 2200 then raise exception 'Invalid fiscal year' using errcode='22023';end if;
 start_date:=make_date(fiscal_year,4,1);end_date:=make_date(fiscal_year+1,4,1);
 return query
 with values_by_month as (
   select f.billing_month as d,null::text as location,nullif(btrim(f.course_name),'') as fee_course,
    f.amount::bigint as billed,case when f.payment_status='paid' then f.amount else 0 end::bigint as settled,
    case when f.payment_status='unpaid' then f.amount else 0 end::bigint as pending,
    0::bigint as cash_fees,0::bigint as other_income,0::bigint as expense
   from public.monthly_fees f where f.team_id=t and f.billing_month>=start_date and f.billing_month<end_date and f.payment_status in ('paid','unpaid')
   union all
   select date_trunc('month',f.paid_at at time zone 'Asia/Tokyo')::date,null,nullif(btrim(f.course_name),''),
    0,0,0,f.amount,0,0
   from public.monthly_fees f where f.team_id=t and f.payment_status='paid'
    and f.paid_at>=start_date::timestamp at time zone 'Asia/Tokyo' and f.paid_at<end_date::timestamp at time zone 'Asia/Tokyo'
   union all
   select date_trunc('month',c.occurred_on)::date,l.name,nullif(btrim(c.course),''),
    0,0,0,0,case when c.kind='income' then c.amount else 0 end,case when c.kind='expense' then c.amount else 0 end
   from public.club_cash_entries_041 c left join public.team_locations l on l.team_id=c.team_id and l.id=c.location_id
   where c.team_id=t and not c.voided and c.occurred_on>=start_date and c.occurred_on<end_date
  )
  select r.d,r.location,r.fee_course,sum(r.billed)::bigint,sum(r.settled)::bigint,sum(r.pending)::bigint,
   sum(r.cash_fees)::bigint,sum(r.other_income)::bigint,sum(r.expense)::bigint
  from values_by_month r group by r.d,r.location,r.fee_course order by r.d,r.location,r.fee_course;
end $$;
revoke all on function public.club_finance_rows_041(uuid,int) from public,anon,authenticated;
grant execute on function public.club_finance_rows_041(uuid,int) to authenticated;
commit;
