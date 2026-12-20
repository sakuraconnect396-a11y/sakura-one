-- Candidate only. Test against the schema-only legacy catalog. No billing writes.
begin;

create schema sakura_sibling_fee_v1;
revoke all on schema sakura_sibling_fee_v1 from public, anon, authenticated;
grant usage on schema sakura_sibling_fee_v1 to authenticated;

create table sakura_sibling_fee_v1.settings (
  team_id uuid primary key references public.teams(id) on delete cascade,
  revision bigint not null default 0 check (revision >= 0),
  enabled boolean not null default false,
  rules jsonb not null default '[]'::jsonb check (jsonb_typeof(rules) = 'array'),
  pairs jsonb not null default '[]'::jsonb check (jsonb_typeof(pairs) = 'array'),
  updated_by uuid,
  updated_at timestamptz
);
alter table sakura_sibling_fee_v1.settings enable row level security;
revoke all on table sakura_sibling_fee_v1.settings from public, anon, authenticated;

create function sakura_sibling_fee_v1.get_settings(p_team_id uuid)
returns jsonb language plpgsql stable security definer set search_path = '' as $$
declare
  v_result jsonb;
begin
  if auth.uid() is null or not public.is_team_coach(p_team_id) then
    raise exception 'Access denied' using errcode = '42501';
  end if;
  select jsonb_build_object('revision', s.revision, 'enabled', s.enabled, 'rules', s.rules, 'pairs', s.pairs)
  into v_result from sakura_sibling_fee_v1.settings s where s.team_id = p_team_id;
  return coalesce(v_result, '{"revision":0,"enabled":false,"rules":[],"pairs":[]}'::jsonb);
end;
$$;

create function sakura_sibling_fee_v1.set_settings(
  p_team_id uuid, p_revision bigint, p_enabled boolean, p_rules jsonb, p_pairs jsonb
)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare
  v_revision bigint;
  v_rules jsonb;
  v_pairs jsonb;
begin
  if auth.uid() is null or not public.is_team_coach(p_team_id) then
    raise exception 'Access denied' using errcode = '42501';
  end if;
  -- Hold the coach membership against concurrent revocation until this write ends.
  perform 1 from public.team_members m
  where m.team_id = p_team_id and m.user_id = auth.uid() and m.role = 'coach' for share;
  if not found then
    raise exception 'Access denied' using errcode = '42501';
  end if;
  if p_revision is null or p_revision < 0 or p_enabled is null or
     jsonb_typeof(p_rules) is distinct from 'array' or jsonb_typeof(p_pairs) is distinct from 'array' then
    raise exception 'Invalid sibling fee settings' using errcode = '22023';
  end if;
  if jsonb_array_length(p_rules) > 1000 or jsonb_array_length(p_pairs) > 5000 then
    raise exception 'Too many sibling fee settings' using errcode = '22023';
  end if;

  insert into sakura_sibling_fee_v1.settings (team_id) values (p_team_id) on conflict do nothing;
  select s.revision into v_revision from sakura_sibling_fee_v1.settings s
  where s.team_id = p_team_id for update;
  if p_revision <> v_revision then
    -- These conflicts require a fresh read, not an automatic PostgREST transaction retry.
    raise exception 'Sibling fee settings changed' using errcode = 'PT409';
  end if;

  -- Every UUID must belong to the caller's team. Rebuild the JSON to discard extra fields.
  -- Existing, deactivated courses can remain in settings; later billing must require active courses.
  if exists (
    select 1
    from jsonb_to_recordset(p_rules) r(course_a uuid, course_b uuid, discount numeric)
    left join public.fee_courses a on a.team_id = p_team_id and a.id = r.course_a
    left join public.fee_courses b on b.team_id = p_team_id and b.id = r.course_b
    where a.id is null or b.id is null or r.discount is null or r.discount < 0
      or r.discount > 2147483647 or r.discount <> trunc(r.discount)
  ) or exists (
    select 1 from jsonb_to_recordset(p_rules) r(course_a uuid, course_b uuid)
    group by least(r.course_a,r.course_b), greatest(r.course_a,r.course_b) having count(*) > 1
  ) then
    raise exception 'Invalid or duplicate course combination' using errcode = '22023';
  end if;
  if exists (
    select 1
    from jsonb_to_recordset(p_pairs) r(athlete_a uuid, athlete_b uuid)
    left join public.athletes a on a.team_id = p_team_id and a.id = r.athlete_a
    left join public.athletes b on b.team_id = p_team_id and b.id = r.athlete_b
    where a.id is null or b.id is null or a.id = b.id
  ) or exists (
    select 1
    from jsonb_to_recordset(p_pairs) r(athlete_a uuid, athlete_b uuid)
    cross join lateral (values (r.athlete_a), (r.athlete_b)) as member(id)
    group by member.id having count(*) > 1
  ) then
    raise exception 'Invalid or overlapping sibling pair' using errcode = '22023';
  end if;

  select coalesce(jsonb_agg(jsonb_build_object('course_a', a, 'course_b', b, 'discount', discount)
                  order by a,b), '[]'::jsonb)
  into v_rules from (
    select least(r.course_a,r.course_b) a, greatest(r.course_a,r.course_b) b, r.discount::integer discount
    from jsonb_to_recordset(p_rules) r(course_a uuid, course_b uuid, discount numeric)
  ) canonical_rule;
  select coalesce(jsonb_agg(jsonb_build_object('athlete_a', a, 'athlete_b', b) order by a,b), '[]'::jsonb)
  into v_pairs from (
    select least(r.athlete_a,r.athlete_b) a, greatest(r.athlete_a,r.athlete_b) b
    from jsonb_to_recordset(p_pairs) r(athlete_a uuid, athlete_b uuid)
  ) canonical_pair;

  update sakura_sibling_fee_v1.settings
  set revision = v_revision + 1, enabled = p_enabled, rules = v_rules, pairs = v_pairs,
      updated_by = auth.uid(), updated_at = statement_timestamp()
  where team_id = p_team_id;
  return jsonb_build_object('revision', v_revision + 1, 'enabled', p_enabled, 'rules', v_rules, 'pairs', v_pairs);
end;
$$;

-- Public Data API wrappers are invokers. Privileged bodies are in the non-exposed schema.
revoke all on function sakura_sibling_fee_v1.get_settings(uuid) from public, anon, authenticated;
revoke all on function sakura_sibling_fee_v1.set_settings(uuid,bigint,boolean,jsonb,jsonb) from public, anon, authenticated;
grant execute on function sakura_sibling_fee_v1.get_settings(uuid) to authenticated;
grant execute on function sakura_sibling_fee_v1.set_settings(uuid,bigint,boolean,jsonb,jsonb) to authenticated;

create function public.get_sibling_fee_settings_v1(p_team_id uuid)
returns jsonb language sql stable security invoker set search_path = '' as $$
  select sakura_sibling_fee_v1.get_settings(p_team_id);
$$;
create function public.set_sibling_fee_settings_v1(
  p_team_id uuid, p_revision bigint, p_enabled boolean, p_rules jsonb, p_pairs jsonb
)
returns jsonb language sql security invoker set search_path = '' as $$
  select sakura_sibling_fee_v1.set_settings(p_team_id, p_revision, p_enabled, p_rules, p_pairs);
$$;
revoke all on function public.get_sibling_fee_settings_v1(uuid) from public, anon, authenticated;
revoke all on function public.set_sibling_fee_settings_v1(uuid,bigint,boolean,jsonb,jsonb) from public, anon, authenticated;
grant execute on function public.get_sibling_fee_settings_v1(uuid) to authenticated;
grant execute on function public.set_sibling_fee_settings_v1(uuid,bigint,boolean,jsonb,jsonb) to authenticated;

commit;
