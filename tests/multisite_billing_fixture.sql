-- Synthetic billing tables with the production billing function captured read-only.
create table public.fee_courses(team_id uuid,id uuid,name text,monthly_fee int,active boolean);
create table public.athlete_fee_settings(team_id uuid,athlete_id uuid,course_id uuid,discount_amount int,payment_method text);
create table public.fee_deadlines(team_id uuid,payment_method text,deadline_type text,month_offset int,deadline_day int);

CREATE OR REPLACE FUNCTION public.generate_monthly_fees(p_team_id uuid, p_billing_month date)
 RETURNS integer
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  v_month date;
  v_count integer;
BEGIN
  IF auth.uid() IS NULL
    OR NOT public.is_team_coach(p_team_id)
  THEN
    RAISE EXCEPTION 'Access denied';
  END IF;

  IF p_billing_month IS NULL THEN
    RAISE EXCEPTION 'Invalid billing month';
  END IF;

  v_month := date_trunc(
    'month', p_billing_month
  )::date;

  INSERT INTO public.monthly_fees (
    team_id,
    athlete_id,
    billing_month,
    course_name,
    base_amount,
    discount_amount,
    payment_method,
    due_date
  )
  SELECT
    s.team_id,
    s.athlete_id,
    v_month,
    c.name,
    c.monthly_fee,
    LEAST(s.discount_amount, c.monthly_fee),
    s.payment_method,
    CASE
      WHEN d.deadline_type = 'month_end'
      THEN (
        m.target_month
        + interval '1 month'
        - interval '1 day'
      )::date

      WHEN d.deadline_type = 'specific_day'
      THEN LEAST(
        m.target_month + (d.deadline_day - 1),
        (
          m.target_month
          + interval '1 month'
          - interval '1 day'
        )::date
      )

      ELSE NULL
    END
  FROM public.athlete_fee_settings s
  JOIN public.athletes a
    ON a.team_id = s.team_id
    AND a.id = s.athlete_id
  JOIN public.fee_courses c
    ON c.team_id = s.team_id
    AND c.id = s.course_id
  LEFT JOIN public.fee_deadlines d
    ON d.team_id = s.team_id
    AND d.payment_method = s.payment_method
  CROSS JOIN LATERAL (
    SELECT (
      v_month + make_interval(
        months => COALESCE(d.month_offset, 0)
      )
    )::date AS target_month
  ) m
  WHERE s.team_id = p_team_id
    AND a.status = 'active'
    AND c.active = true
  ON CONFLICT (
    team_id, athlete_id, billing_month
  ) DO NOTHING;

  GET DIAGNOSTICS v_count = ROW_COUNT;

  RETURN v_count;
END;
$function$;

insert into public.fee_courses
select team_id,id,'Fixture free-choice course',1234,true from public.athletes where name='Synthetic A';
insert into public.athlete_fee_settings
select team_id,id,id,0,'cash' from public.athletes where name='Synthetic A';

begin;
set local role authenticated;
set local request.jwt.claim.sub = '10000000-0000-0000-0000-000000000001';
do $$
declare team uuid := '00000000-0000-0000-0000-000000000001';
begin
  if public.generate_monthly_fees(team,'2027-01-01') <> 1 then raise exception 'Expected one fee across three sites'; end if;
  if public.generate_monthly_fees(team,'2027-01-15') <> 0 then raise exception 'Duplicate monthly fee generated'; end if;
  if (select count(*) from public.monthly_fees where team_id=team and billing_month='2027-01-01' and amount=1234) <> 1
  then raise exception 'Unexpected monthly bill across three sites'; end if;
end $$;
rollback;
