-- Unapplied candidate. Isolated fixtures only. No identities, totals or rank results are exposed.
-- private must NOT be configured as an exposed PostgREST schema.
begin;

create schema if not exists private;

-- Exact mapping only. Unknown/multi-valued legacy event strings never match a board.
create function private.discipline_ranking_key_v1(p_event text)
returns text language sql immutable strict set search_path = '' as $$
  select case pg_catalog.btrim(p_event)
    when '中長距離' then 'middle_long' when 'ロード・駅伝' then 'road_relay'
    when '短距離' then 'sprint' when 'ハードル' then 'hurdles' when 'リレー' then 'relay'
    when '跳躍' then 'jumps' when '投てき' then 'throws' when '混成' then 'combined'
    when '競歩' then 'race_walk' when 'その他' then 'other'
    else null end;
$$;

create function private.discipline_ranking_default_metric_v1(p_discipline text)
returns text language sql immutable strict set search_path = '' as $$
  select case
    when p_discipline in ('middle_long','road_relay') then 'distance'
    when p_discipline in ('sprint','hurdles','relay','jumps','throws','combined','race_walk','other') then 'days'
    else null end;
$$;

create table private.discipline_ranking_boards_v1 (
  team_id uuid not null references public.teams(id) on delete cascade,
  discipline text not null check (private.discipline_ranking_default_metric_v1(discipline) is not null),
  -- Team-wide canonical duration basis was not found in the audited branch.
  -- Do not allow duration, custom metrics, or health-derived values in this candidate.
  metric text not null check (metric = 'days' or (metric = 'distance' and discipline in ('middle_long','road_relay'))),
  enabled boolean not null default false,
  athlete_visible boolean not null default false check (enabled or not athlete_visible),
  revision bigint not null check (revision > 0),
  updated_by uuid not null,
  updated_at timestamptz not null default pg_catalog.statement_timestamp(),
  primary key (team_id, discipline)
);
alter table private.discipline_ranking_boards_v1 enable row level security;
revoke all on private.discipline_ranking_boards_v1 from public, anon, authenticated;

-- No profile or JWT user metadata is trusted for coach permissions.
create function private.discipline_ranking_require_coach_v1(p_team uuid)
returns void language plpgsql stable security invoker set search_path = '' as $$
begin
  if auth.uid() is null or not exists (
    select 1 from public.team_members m
    where m.team_id = p_team and m.user_id = auth.uid() and m.role = 'coach'
  ) then
    raise exception 'Not authorized' using errcode = '42501';
  end if;
end $$;

create function private.get_discipline_ranking_settings_v1(p_team uuid, p_discipline text)
returns table(metric text, enabled boolean, athlete_visible boolean, revision bigint)
language plpgsql stable security definer set search_path = '' as $$
declare
  v_default text := private.discipline_ranking_default_metric_v1(p_discipline);
begin
  perform private.discipline_ranking_require_coach_v1(p_team);
  if v_default is null then raise exception 'Invalid discipline' using errcode = '22023'; end if;
  return query select b.metric,b.enabled,b.athlete_visible,b.revision
    from private.discipline_ranking_boards_v1 b where b.team_id = p_team and b.discipline = p_discipline;
  if not found then return query select v_default,false,false,0::bigint; end if;
end $$;

create function private.save_discipline_ranking_settings_v1(
  p_team uuid, p_discipline text, p_metric text, p_enabled boolean, p_athlete_visible boolean, p_expected_revision bigint
) returns table(metric text, enabled boolean, athlete_visible boolean, revision bigint)
language plpgsql security definer set search_path = '' as $$
begin
  perform private.discipline_ranking_require_coach_v1(p_team);
  if private.discipline_ranking_default_metric_v1(p_discipline) is null or
    p_metric is null or not (p_metric = 'days' or (p_metric = 'distance' and p_discipline in ('middle_long','road_relay'))) or
    p_enabled is null or p_athlete_visible is null or (not p_enabled and p_athlete_visible) or
    p_expected_revision is null or p_expected_revision < 0 then
    raise exception 'Invalid ranking settings' using errcode = '22023';
  end if;
  -- Both create and update compare the exact revision. Two editors cannot silently overwrite one another.
  if p_expected_revision = 0 then
    return query insert into private.discipline_ranking_boards_v1 as b
      (team_id, discipline, metric, enabled, athlete_visible, revision, updated_by)
      values (p_team,p_discipline,p_metric,p_enabled,p_athlete_visible,1,auth.uid())
      on conflict (team_id, discipline) do nothing
      returning b.metric,b.enabled,b.athlete_visible,b.revision;
  else
    return query update private.discipline_ranking_boards_v1 b
      set metric=p_metric, enabled=p_enabled, athlete_visible=p_athlete_visible,
          revision=b.revision+1, updated_by=auth.uid(), updated_at=pg_catalog.statement_timestamp()
      where b.team_id=p_team and b.discipline=p_discipline and b.revision=p_expected_revision
      returning b.metric,b.enabled,b.athlete_visible,b.revision;
  end if;
  if not found then raise exception 'Ranking settings changed; reload before saving' using errcode = '40001'; end if;
end $$;

-- Only discover the caller's own explicitly enabled board. A future results RPC
-- must repeat this lookup (not trust a discipline/revision supplied by the client).
create function private.get_own_discipline_ranking_board_v1(p_team uuid)
returns table(discipline text, metric text, revision bigint)
language plpgsql stable security definer set search_path = '' as $$
declare
  v_discipline text;
  v_count bigint;
begin
  if auth.uid() is null or not exists (
    select 1 from public.team_members m
    where m.team_id=p_team and m.user_id=auth.uid() and m.role='athlete'
  ) then
    raise exception 'Not authorized' using errcode = '42501';
  end if;
  select count(*), min(private.discipline_ranking_key_v1(a.event))
    into v_count,v_discipline from public.athletes a
    where a.team_id=p_team and a.user_id=auth.uid() and a.status='active';
  if v_count <> 1 or v_discipline is null then return; end if;
  return query select b.discipline,b.metric,b.revision from private.discipline_ranking_boards_v1 b
    where b.team_id=p_team and b.discipline=v_discipline and b.enabled and b.athlete_visible;
end $$;

-- The exposed wrappers are invoker-only and use the guarded internal functions.
create function public.get_discipline_ranking_settings_v1(p_team uuid, p_discipline text)
returns table(metric text, enabled boolean, athlete_visible boolean, revision bigint)
language sql stable security invoker set search_path = '' as $$
  select * from private.get_discipline_ranking_settings_v1(p_team,p_discipline)
$$;
create function public.save_discipline_ranking_settings_v1(
  p_team uuid, p_discipline text, p_metric text, p_enabled boolean, p_athlete_visible boolean, p_expected_revision bigint
) returns table(metric text, enabled boolean, athlete_visible boolean, revision bigint)
language sql security invoker set search_path = '' as $$
  select * from private.save_discipline_ranking_settings_v1(p_team,p_discipline,p_metric,p_enabled,p_athlete_visible,p_expected_revision)
$$;
create function public.get_own_discipline_ranking_board_v1(p_team uuid)
returns table(discipline text, metric text, revision bigint)
language sql stable security invoker set search_path = '' as $$
  select * from private.get_own_discipline_ranking_board_v1(p_team)
$$;

revoke all on function private.discipline_ranking_key_v1(text), private.discipline_ranking_default_metric_v1(text),
  private.discipline_ranking_require_coach_v1(uuid) from public,anon,authenticated;
revoke all on function private.get_discipline_ranking_settings_v1(uuid,text),
  private.save_discipline_ranking_settings_v1(uuid,text,text,boolean,boolean,bigint),
  private.get_own_discipline_ranking_board_v1(uuid),
  public.get_discipline_ranking_settings_v1(uuid,text),
  public.save_discipline_ranking_settings_v1(uuid,text,text,boolean,boolean,bigint),
  public.get_own_discipline_ranking_board_v1(uuid) from public,anon,authenticated;
grant usage on schema private to authenticated;
grant execute on function private.get_discipline_ranking_settings_v1(uuid,text),
  private.save_discipline_ranking_settings_v1(uuid,text,text,boolean,boolean,bigint),
  private.get_own_discipline_ranking_board_v1(uuid),
  public.get_discipline_ranking_settings_v1(uuid,text),
  public.save_discipline_ranking_settings_v1(uuid,text,text,boolean,boolean,bigint),
  public.get_own_discipline_ranking_board_v1(uuid) to authenticated;

commit;
