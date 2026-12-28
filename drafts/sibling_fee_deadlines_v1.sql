-- Candidate only. Apply after sibling_fee_enrollment_v1.sql on an isolated database.
-- Existing fee rows are not changed; the shared issuance plan reads the deadline rules.
begin;
create function public.set_fee_deadline_v1(
  p_team_id uuid,p_payment_method text,p_deadline_type text,
  p_month_offset integer,p_deadline_day integer,p_expected jsonb
) returns jsonb language plpgsql security definer set search_path = '' as $$
declare
  v_current jsonb := 'null'::jsonb;
  v_row public.fee_deadlines%rowtype;
  v_new jsonb;
begin
  perform sakura_sibling_fee_v1.lock_enrollment(p_team_id);
  if p_payment_method is null or p_payment_method not in ('cash','bank')
     or p_deadline_type is null or p_deadline_type not in ('specific_day','month_end','none')
     or p_month_offset is null or p_month_offset not in (-1,0)
     or (p_deadline_type='none' and p_month_offset<>0)
     or (p_deadline_type='specific_day' and (p_deadline_day is null or p_deadline_day not between 1 and 31))
     or (p_deadline_type<>'specific_day' and p_deadline_day is not null) then
    raise exception 'Invalid deadline' using errcode='22023';
  end if;
  select d.* into v_row from public.fee_deadlines d
  where d.team_id=p_team_id and d.payment_method=p_payment_method for update;
  if found then
    v_current := jsonb_build_object('deadline_type',v_row.deadline_type,'month_offset',v_row.month_offset,'deadline_day',v_row.deadline_day);
  end if;
  if v_current is distinct from coalesce(p_expected,'null'::jsonb) then
    raise exception 'Fee deadline changed' using errcode='PT409';
  end if;
  v_new := jsonb_build_object('deadline_type',p_deadline_type,'month_offset',p_month_offset,'deadline_day',p_deadline_day);
  if v_current is distinct from v_new then
    insert into public.fee_deadlines(team_id,payment_method,deadline_type,month_offset,deadline_day)
      values (p_team_id,p_payment_method,p_deadline_type,p_month_offset,p_deadline_day)
    on conflict (team_id,payment_method) do update
      set deadline_type=excluded.deadline_type,month_offset=excluded.month_offset,deadline_day=excluded.deadline_day;
  end if;
  return v_new;
end;
$$;
revoke all on function public.set_fee_deadline_v1(uuid,text,text,integer,integer,jsonb) from public,anon,authenticated;
grant execute on function public.set_fee_deadline_v1(uuid,text,text,integer,integer,jsonb) to authenticated;
commit;
