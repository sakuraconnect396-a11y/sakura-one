-- Candidate only. Apply after sibling_fee_settings_v1.sql to a schema-only test database.
-- Keep the existing issuer's signature and privileges: old clients use the same lock.
begin;

alter table public.monthly_fees add column sibling_discount_amount integer not null default 0,
  add constraint monthly_fees_sibling_discount_v1
    check (sibling_discount_amount between 0 and discount_amount);
grant select (sibling_discount_amount) on public.monthly_fees to authenticated;

-- Shared read-only computation: both the coach preview and the issuer use these rows.
-- This internal helper is not callable by API roles.
create function sakura_sibling_fee_v1.issuance_rows(p_team_id uuid,p_month date)
returns table(athlete_id uuid, course_name text, base_amount integer, discount_amount integer,
  sibling_discount integer, paired boolean, payment_method text, due_date date)
language sql stable set search_path = '' as $$
  with candidates as materialized (
    select s.athlete_id, s.course_id, c.name, c.monthly_fee,
      least(s.discount_amount,c.monthly_fee) as individual_discount,
      s.payment_method,
      case
        when d.deadline_type = 'month_end' then (m.target_month + interval '1 month' - interval '1 day')::date
        when d.deadline_type = 'specific_day' then least(m.target_month + (d.deadline_day - 1),
          (m.target_month + interval '1 month' - interval '1 day')::date)
        else null
      end as due_date
    from public.athlete_fee_settings s
    join public.athletes a on a.team_id = s.team_id and a.id = s.athlete_id
    join public.fee_courses c on c.team_id = s.team_id and c.id = s.course_id
    left join public.fee_deadlines d on d.team_id = s.team_id and d.payment_method = s.payment_method
    cross join lateral (
      select (p_month + make_interval(months => coalesce(d.month_offset,0)))::date as target_month
    ) m
    where s.team_id = p_team_id and a.status = 'active' and c.active
      and not exists (
        select 1 from public.monthly_fees f
        where f.team_id = s.team_id and f.athlete_id = s.athlete_id and f.billing_month = p_month
      )
  ), config as (
    select s.enabled,s.rules,s.pairs from sakura_sibling_fee_v1.settings s where s.team_id=p_team_id
  ), eligible as (
    select a.athlete_id as first_id, b.athlete_id as second_id, r.discount,
      -- Split evenly where possible. A stable UUID order gets the odd yen.
      -- Move excess to the other row if one course costs less than its half.
      least(a.monthly_fee, greatest(r.discount - b.monthly_fee,
        r.discount / 2 + r.discount % 2)) as first_share
    from config cfg
    cross join lateral jsonb_to_recordset(cfg.pairs) p(athlete_a uuid,athlete_b uuid)
    join candidates a on a.athlete_id = p.athlete_a
    join candidates b on b.athlete_id = p.athlete_b
    join jsonb_to_recordset(cfg.rules) r(course_a uuid,course_b uuid,discount integer)
      on r.course_a = least(a.course_id,b.course_id) and r.course_b = greatest(a.course_id,b.course_id)
    where cfg.enabled
      and p_month >= date_trunc('month',statement_timestamp() at time zone 'Asia/Tokyo')::date
      and a.individual_discount = 0 and b.individual_discount = 0
      and r.discount > 0 and r.discount <= a.monthly_fee::bigint + b.monthly_fee
  ), shares as materialized (
    select first_id as athlete_id, first_share as discount from eligible
    union all
    select second_id, discount - first_share from eligible
  )
  select c.athlete_id,c.name::text,c.monthly_fee,
    c.individual_discount + coalesce(s.discount,0),coalesce(s.discount,0),s.athlete_id is not null,
    c.payment_method::text,c.due_date
  from candidates c left join shares s on s.athlete_id=c.athlete_id;
$$;
revoke all on function sakura_sibling_fee_v1.issuance_rows(uuid,date) from public,anon,authenticated;

create function public.preview_monthly_fees_v1(p_team_id uuid,p_billing_month date)
returns jsonb language plpgsql stable security definer set search_path = '' as $$
begin
  if auth.uid() is null or not public.is_team_coach(p_team_id) then
    raise exception 'Access denied' using errcode = '42501';
  end if;
  if p_billing_month is null or not isfinite(p_billing_month)
    or p_billing_month < date '2000-01-01' or p_billing_month >= date '2100-01-01'
    or extract(day from p_billing_month) <> 1 then
    raise exception 'Invalid billing month' using errcode = '22023';
  end if;
  return (
    select jsonb_build_object('billing_month',p_billing_month,'new_count',count(*),
      'existing_count',(select count(*) from public.monthly_fees f
        where f.team_id=p_team_id and f.billing_month=p_billing_month),
      'pair_count',count(*) filter(where r.paired)/2,
      'sibling_discount',coalesce(sum(r.sibling_discount),0),
      'amount',coalesce(sum(r.base_amount::bigint-r.discount_amount),0))
    from sakura_sibling_fee_v1.issuance_rows(p_team_id,p_billing_month) r
  );
end;
$$;
revoke all on function public.preview_monthly_fees_v1(uuid,date) from public,anon,authenticated;
grant execute on function public.preview_monthly_fees_v1(uuid,date) to authenticated;

create or replace function public.generate_monthly_fees(p_team_id uuid, p_billing_month date)
returns integer language plpgsql security definer set search_path = '' as $$
declare
  v_month date;
  v_count integer;
  v_pair_rows integer;
  v_inserted_pair_rows integer;
begin
  if auth.uid() is null or not public.is_team_coach(p_team_id) then
    raise exception 'Access denied' using errcode = '42501';
  end if;
  perform 1 from public.team_members m
  where m.team_id = p_team_id and m.user_id = auth.uid() and m.role = 'coach' for share;
  if not found then
    raise exception 'Access denied' using errcode = '42501';
  end if;
  if p_billing_month is null or not isfinite(p_billing_month) then
    raise exception 'Invalid billing month' using errcode = '22023';
  end if;
  v_month := date_trunc('month',p_billing_month::timestamp)::date;

  -- The settings writer takes the same row lock, including on the first write.
  insert into sakura_sibling_fee_v1.settings(team_id) values(p_team_id) on conflict do nothing;
  perform 1
  from sakura_sibling_fee_v1.settings s where s.team_id = p_team_id for update;

  with candidates as materialized (
    select * from sakura_sibling_fee_v1.issuance_rows(p_team_id,v_month)
  ), issued as (
    insert into public.monthly_fees(
      team_id,athlete_id,billing_month,course_name,base_amount,discount_amount,
      sibling_discount_amount,payment_method,due_date
    )
    select p_team_id,c.athlete_id,v_month,c.course_name,c.base_amount,
      c.discount_amount,c.sibling_discount,c.payment_method,c.due_date
    from candidates c
    on conflict(team_id,athlete_id,billing_month) do nothing
    returning athlete_id
  )
  select count(i.athlete_id),count(*) filter(where c.paired),
    count(i.athlete_id) filter(where c.paired)
  into v_count,v_pair_rows,v_inserted_pair_rows
  from candidates c left join issued i on i.athlete_id=c.athlete_id;

  -- Defense in depth if a separate privileged maintenance writer bypasses the lock.
  if v_pair_rows <> v_inserted_pair_rows then
    -- These conflicts require a fresh read, not an automatic PostgREST transaction retry.
    raise exception 'Monthly fees changed during issuance' using errcode = 'PT409';
  end if;
  return v_count;
end;
$$;

commit;
