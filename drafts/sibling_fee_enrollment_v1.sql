-- Forward candidate: install only after sibling_fee_settings_v1 and sibling_fee_issue_v1.
-- This migration creates no courses, assignments, invoices, or notifications.
begin;

create function sakura_sibling_fee_v1.lock_enrollment(p_team_id uuid)
returns void language plpgsql security invoker set search_path = '' as $$
begin
  perform 1 from public.team_members m
  where m.team_id = p_team_id and m.user_id = auth.uid() and m.role = 'coach' for share;
  if not found then
    raise exception 'Access denied' using errcode = '42501';
  end if;

  -- Same lock order as sibling settings and fee issuance.
  insert into sakura_sibling_fee_v1.settings(team_id) values(p_team_id) on conflict do nothing;
  perform 1 from sakura_sibling_fee_v1.settings s where s.team_id = p_team_id for update;
end;
$$;
revoke all on function sakura_sibling_fee_v1.lock_enrollment(uuid) from public, anon, authenticated;

create function public.get_fee_enrollment_v1(p_team_id uuid,p_athlete_id uuid)
returns jsonb language plpgsql stable security definer set search_path = '' as $$
declare
  v_current jsonb;
begin
  if auth.uid() is null or not public.is_team_coach(p_team_id) then
    raise exception 'Access denied' using errcode = '42501';
  end if;
  if not exists(select 1 from public.athletes a
    where a.team_id=p_team_id and a.id=p_athlete_id and a.status='active') then
    raise exception 'Active athlete required' using errcode = '22023';
  end if;
  select jsonb_build_object('course_id',s.course_id,'payment_method',s.payment_method,
           'discount_amount',s.discount_amount) into v_current
  from public.athlete_fee_settings s where s.team_id=p_team_id and s.athlete_id=p_athlete_id;
  return coalesce(v_current,'null'::jsonb);
end;
$$;

create function public.create_fee_course_v1(p_team_id uuid,p_course_id uuid,p_name text,p_monthly_fee integer)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare
  v_name text := btrim(p_name);
  v_course public.fee_courses%rowtype;
begin
  perform sakura_sibling_fee_v1.lock_enrollment(p_team_id);
  if p_course_id is null or v_name is null or char_length(v_name) not between 1 and 60
    or v_name ~ '[[:cntrl:]]' or p_monthly_fee is null or p_monthly_fee < 0 then
    raise exception 'Invalid course name or monthly amount' using errcode = '22023';
  end if;

  -- Caller supplies one UUID per creation attempt. Safe to retry after a lost response.
  select c.* into v_course from public.fee_courses c where c.team_id=p_team_id and c.id=p_course_id;
  if found then
    if v_course.name <> v_name or v_course.monthly_fee <> p_monthly_fee or not v_course.active then
      raise exception 'Course already exists with different details' using errcode = 'PT409';
    end if;
  else
    if exists(select 1 from public.fee_courses c where c.team_id=p_team_id and c.active
      and lower(btrim(c.name))=lower(v_name)) then
      raise exception 'Active course name already exists' using errcode = 'PT409';
    end if;
    insert into public.fee_courses as c(id,team_id,name,monthly_fee)
    values(p_course_id,p_team_id,v_name,p_monthly_fee) on conflict(id) do nothing
    returning c.* into v_course;
    if not found then
      raise exception 'Course could not be created with this identifier' using errcode = 'PT409';
    end if;
  end if;
  return jsonb_build_object('id',v_course.id,'name',v_course.name,'monthly_fee',v_course.monthly_fee);
end;
$$;

create function public.save_fee_enrollment_v1(
  p_team_id uuid,p_athlete_id uuid,p_course_id uuid,p_payment_method text,p_expected jsonb
)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare
  v_fee integer;
  v_current jsonb;
  v_existing public.athlete_fee_settings%rowtype;
  v_discount integer;
begin
  perform sakura_sibling_fee_v1.lock_enrollment(p_team_id);
  if p_payment_method is null or p_payment_method not in ('bank','cash') then
    raise exception 'Select bank or cash' using errcode = '22023';
  end if;
  perform 1 from public.athletes a
  where a.team_id=p_team_id and a.id=p_athlete_id and a.status='active' for share;
  if not found then
    raise exception 'Active athlete required' using errcode = '22023';
  end if;
  select c.monthly_fee into v_fee from public.fee_courses c
  where c.team_id=p_team_id and c.id=p_course_id and c.active for share;
  if not found then
    raise exception 'Active course required' using errcode = '22023';
  end if;
  select s.* into v_existing from public.athlete_fee_settings s
  where s.team_id=p_team_id and s.athlete_id=p_athlete_id for update;
  if found then
    v_current := jsonb_build_object('course_id',v_existing.course_id,
      'payment_method',v_existing.payment_method,'discount_amount',v_existing.discount_amount);
    v_discount := v_existing.discount_amount;
  else
    v_current := 'null'::jsonb;
    v_discount := 0;
  end if;

  if v_current is distinct from coalesce(p_expected,'null'::jsonb) then
    raise exception 'Fee enrollment changed' using errcode = 'PT409';
  end if;
  if v_discount > v_fee then
    raise exception 'Existing individual discount is greater than this monthly fee' using errcode = '22023';
  end if;
  if v_current = 'null'::jsonb then
    insert into public.athlete_fee_settings(team_id,athlete_id,course_id,payment_method)
    values(p_team_id,p_athlete_id,p_course_id,p_payment_method)
    on conflict(team_id,athlete_id) do nothing;
    if not found then
      raise exception 'Fee enrollment changed' using errcode = 'PT409';
    end if;
  elsif v_existing.course_id <> p_course_id or v_existing.payment_method <> p_payment_method then
    update public.athlete_fee_settings set course_id=p_course_id,payment_method=p_payment_method
    where team_id=p_team_id and athlete_id=p_athlete_id;
  end if;
  return jsonb_build_object('course_id',p_course_id,'payment_method',p_payment_method,'discount_amount',v_discount);
end;
$$;

revoke all on function public.get_fee_enrollment_v1(uuid,uuid),
  public.create_fee_course_v1(uuid,uuid,text,integer),
  public.save_fee_enrollment_v1(uuid,uuid,uuid,text,jsonb) from public, anon, authenticated;
grant execute on function public.get_fee_enrollment_v1(uuid,uuid),
  public.create_fee_course_v1(uuid,uuid,text,integer),
  public.save_fee_enrollment_v1(uuid,uuid,uuid,text,jsonb) to authenticated;

commit;
