-- Candidate only. Apply after sibling_fee_enrollment_v1.sql in an isolated database.
-- Existing invoices, course assignments, and discount rules are never rewritten.
begin;
create function public.update_fee_course_price_v1(
  p_team_id uuid,p_course_id uuid,p_expected_monthly_fee integer,p_monthly_fee integer
) returns jsonb language plpgsql security definer set search_path = '' as $$
declare
  v_course public.fee_courses%rowtype;
begin
  perform sakura_sibling_fee_v1.lock_enrollment(p_team_id);
  if p_monthly_fee is null or p_monthly_fee < 0 or p_expected_monthly_fee is null
    or p_expected_monthly_fee < 0 then
    raise exception 'Invalid monthly fee' using errcode = '22023';
  end if;
  select c.* into v_course from public.fee_courses c
    where c.team_id=p_team_id and c.id=p_course_id and c.active for update;
  if not found then
    raise exception 'Active course required' using errcode = '22023';
  end if;
  if v_course.monthly_fee <> p_expected_monthly_fee then
    raise exception 'Course price changed' using errcode = 'PT409';
  end if;
  if v_course.monthly_fee <> p_monthly_fee then
    if exists(select 1 from public.athlete_fee_settings s
      where s.team_id=p_team_id and s.course_id=p_course_id and s.discount_amount>p_monthly_fee) then
      raise exception 'Existing individual discount exceeds price' using errcode = 'PT422';
    end if;
    if exists(
      select 1 from sakura_sibling_fee_v1.settings s
      cross join lateral jsonb_to_recordset(s.rules) r(course_a uuid,course_b uuid,discount integer)
      join public.fee_courses a on a.team_id=p_team_id and a.id=r.course_a
      join public.fee_courses b on b.team_id=p_team_id and b.id=r.course_b
      where s.team_id=p_team_id and p_course_id in (r.course_a,r.course_b)
        and r.discount::bigint >
          (case when a.id=p_course_id then p_monthly_fee else a.monthly_fee end)::bigint +
          (case when b.id=p_course_id then p_monthly_fee else b.monthly_fee end)::bigint
    ) then
      raise exception 'Existing sibling discount exceeds combined price' using errcode = 'PT422';
    end if;
    update public.fee_courses c set monthly_fee=p_monthly_fee
      where c.team_id=p_team_id and c.id=p_course_id returning c.* into v_course;
  end if;
  return jsonb_build_object('id',v_course.id,'name',v_course.name,'monthly_fee',v_course.monthly_fee);
end;
$$;
revoke all on function public.update_fee_course_price_v1(uuid,uuid,integer,integer) from public,anon,authenticated;
grant execute on function public.update_fee_course_price_v1(uuid,uuid,integer,integer) to authenticated;
commit;
