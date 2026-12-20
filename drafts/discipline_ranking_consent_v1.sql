-- Unapplied candidate. Requires the settings and legacy preferences drafts' contracts.
-- Consent is for this JST calendar month only; no historical backfill or results endpoint.
begin;

create table private.discipline_ranking_consents_v1 (
  team_id uuid not null,
  athlete_id uuid not null,
  user_id uuid not null,
  role text not null check (role in ('athlete','parent')),
  discipline text not null,
  metric text not null,
  revision bigint not null check (revision > 0),
  month date not null,
  eligible_from date not null,
  primary key (team_id, athlete_id, user_id, role, month),
  foreign key (team_id, athlete_id) references public.athletes(team_id,id) on delete cascade
);
create index on private.discipline_ranking_consents_v1 (team_id,user_id,role);
alter table private.discipline_ranking_consents_v1 enable row level security;
revoke all on private.discipline_ranking_consents_v1 from public,anon,authenticated;

create function private.discipline_ranking_consent_v1(
  p_team uuid,p_athlete uuid,p_role text,p_month date,p_discipline text,p_metric text,p_revision bigint,p_allow boolean
) returns void language plpgsql security definer set search_path='' as $$
declare
  v_user uuid := auth.uid();
  v_today date := (pg_catalog.statement_timestamp() at time zone 'Asia/Tokyo')::date;
  v_athlete public.athletes%rowtype;
begin
  if v_user is null or p_team is null or p_athlete is null or p_allow is null
     or p_role is null or p_role not in ('athlete','parent') then
    raise exception 'Not authorized' using errcode='42501';
  end if;
  -- Withdrawal only affects the caller's own approvals, even with no current
  -- role/link or when the board is off. Clearing all months prevents stale approvals.
  if not p_allow then
    perform 1 from public.athletes a where a.team_id=p_team and a.id=p_athlete for no key update;
    delete from private.discipline_ranking_consents_v1 c
      where c.team_id=p_team and c.athlete_id=p_athlete and c.user_id=v_user and c.role=p_role;
    return;
  end if;

  -- Serialize against membership removal, roster edits, and link invalidation.
  perform 1 from public.team_members m where m.team_id=p_team and m.user_id=v_user and m.role=p_role for share;
  if not found then raise exception 'Not authorized' using errcode='42501'; end if;
  select * into v_athlete from public.athletes a where a.team_id=p_team and a.id=p_athlete for no key update;
  if not found or v_athlete.status is distinct from 'active' or
     (p_role='athlete' and (v_athlete.user_id is distinct from v_user or
       (select count(*) from public.athletes a where a.team_id=p_team and a.user_id=v_user and a.status='active') <> 1))
     or (p_role='parent' and (v_athlete.user_id is null or v_athlete.user_id=v_user or not exists (
       select 1 from public.parent_links l where l.team_id=p_team and l.athlete_id=p_athlete and l.parent_user_id=v_user
     ))) then raise exception 'Not authorized' using errcode='42501'; end if;

  if p_month is distinct from pg_catalog.date_trunc('month',v_today::timestamp)::date
     or p_discipline is null or private.discipline_ranking_key_v1(v_athlete.event) is distinct from p_discipline
     or not exists (select 1 from private.discipline_ranking_boards_v1 b where b.team_id=p_team
       and b.discipline=p_discipline and b.metric=p_metric and b.revision=p_revision and b.enabled and b.athlete_visible)
     then raise exception 'Ranking settings or month changed' using errcode='40001'; end if;

  if exists (select 1 from public.training_ranking_preferences p where p.team_id=p_team
    and p.athlete_id=p_athlete and p.user_id=v_user and p.visibility in ('anonymous','excluded')) then
    raise exception 'An existing privacy choice prevents named ranking consent' using errcode='42501';
  end if;

  insert into private.discipline_ranking_consents_v1 as c
    (team_id,athlete_id,user_id,role,discipline,metric,revision,month,eligible_from)
  values (p_team,p_athlete,v_user,p_role,p_discipline,p_metric,p_revision,p_month,v_today+1)
  on conflict (team_id,athlete_id,user_id,role,month) do update
    set discipline=excluded.discipline,metric=excluded.metric,revision=excluded.revision,eligible_from=excluded.eligible_from
    where (c.discipline,c.metric,c.revision) is distinct from (excluded.discipline,excluded.metric,excluded.revision);
end $$;

-- Never expose this helper as an API. NULL = no permission to include named results.
-- Stale, duplicate and unresolved relationships are handled conservatively.
create function private.discipline_ranking_eligible_from_v1(p_team uuid,p_athlete uuid,p_month date)
returns date language sql stable security invoker set search_path='' as $$
  with subject as (
    select a.user_id,b.discipline,b.metric,b.revision
    from public.athletes a join private.discipline_ranking_boards_v1 b
      on b.team_id=a.team_id and b.discipline=private.discipline_ranking_key_v1(a.event)
    where a.team_id=p_team and a.id=p_athlete and a.status='active' and a.user_id is not null
      and b.enabled and b.athlete_visible
      and p_month=pg_catalog.date_trunc('month',pg_catalog.statement_timestamp() at time zone 'Asia/Tokyo')::date
      and (select count(*) from public.athletes z where z.team_id=p_team and z.user_id=a.user_id and z.status='active')=1
  ), parties as (
    select s.user_id,'athlete'::text role from subject s
    union
    select l.parent_user_id,'parent'::text from public.parent_links l where l.team_id=p_team and l.athlete_id=p_athlete
  )
  select case when count(*)>0 and count(c.eligible_from)=count(*) then max(c.eligible_from) end
  from subject s cross join parties t
  left join public.team_members m on m.team_id=p_team and m.user_id=t.user_id and m.role=t.role
  left join private.discipline_ranking_consents_v1 c on c.team_id=p_team and c.athlete_id=p_athlete
    and c.user_id=m.user_id and c.role=t.role and c.month=p_month and c.discipline=s.discipline
    and c.metric=s.metric and c.revision=s.revision
    and not exists (select 1 from public.training_ranking_preferences p where p.team_id=p_team
      and p.athlete_id=p_athlete and p.user_id=t.user_id and p.visibility in ('anonymous','excluded'));
$$;

create function private.reset_discipline_ranking_roster_v1()
returns trigger language plpgsql security definer set search_path='' as $$
begin
  if tg_op <> 'INSERT' then
    delete from private.discipline_ranking_consents_v1 c where c.team_id=old.team_id and c.athlete_id=old.id;
  end if;
  -- A second active profile renders the identity ambiguous. Invalidate its other
  -- approvals as well, so resolving the ambiguity cannot resurrect old consent.
  if tg_op <> 'INSERT' and old.user_id is not null then
    delete from private.discipline_ranking_consents_v1 c using public.athletes a
      where a.team_id=old.team_id and a.user_id=old.user_id and c.team_id=a.team_id and c.athlete_id=a.id;
  end if;
  if tg_op <> 'DELETE' and new.user_id is not null then
    delete from private.discipline_ranking_consents_v1 c using public.athletes a
      where a.team_id=new.team_id and a.user_id=new.user_id and c.team_id=a.team_id and c.athlete_id=a.id;
  end if;
  if tg_op='DELETE' then return old; end if;
  return new;
end $$;
create trigger discipline_rank_roster_insert_v1 before insert on public.athletes for each row
  execute function private.reset_discipline_ranking_roster_v1();
create trigger discipline_rank_roster_update_v1 before update on public.athletes for each row
  when ((old.team_id,old.id,old.user_id,old.status,old.event) is distinct from (new.team_id,new.id,new.user_id,new.status,new.event))
  execute function private.reset_discipline_ranking_roster_v1();
create trigger discipline_rank_roster_delete_v1 before delete on public.athletes for each row
  execute function private.reset_discipline_ranking_roster_v1();

create function private.reset_discipline_ranking_member_v1()
returns trigger language plpgsql security definer set search_path='' as $$
begin
  -- Invalidate the whole approval group too, including when a removed guardian's
  -- last link is cleaned up later. Cohort changes never silently enable display.
  delete from private.discipline_ranking_consents_v1 c where c.team_id=old.team_id and
    ((c.user_id=old.user_id and c.role=old.role) or
     (old.role='parent' and exists (select 1 from public.parent_links l where l.team_id=old.team_id
       and l.athlete_id=c.athlete_id and l.parent_user_id=old.user_id)));
  return null;
end $$;
create trigger discipline_rank_membership_delete_v1 after delete on public.team_members for each row
  execute function private.reset_discipline_ranking_member_v1();
create trigger discipline_rank_membership_update_v1 after update on public.team_members for each row
  when ((old.team_id,old.user_id,old.role) is distinct from (new.team_id,new.user_id,new.role))
  execute function private.reset_discipline_ranking_member_v1();

create function private.reset_discipline_ranking_link_v1()
returns trigger language plpgsql security definer set search_path='' as $$
begin
  if tg_op <> 'INSERT' then
    perform 1 from public.athletes a where a.team_id=old.team_id and a.id=old.athlete_id for no key update;
    delete from private.discipline_ranking_consents_v1 c where c.team_id=old.team_id and c.athlete_id=old.athlete_id;
  end if;
  if tg_op <> 'DELETE' then
    perform 1 from public.athletes a where a.team_id=new.team_id and a.id=new.athlete_id for no key update;
    delete from private.discipline_ranking_consents_v1 c where c.team_id=new.team_id and c.athlete_id=new.athlete_id;
  end if;
  return null;
end $$;
create trigger discipline_rank_link_insert_v1 after insert on public.parent_links for each row
  execute function private.reset_discipline_ranking_link_v1();
create trigger discipline_rank_link_delete_v1 after delete on public.parent_links for each row
  execute function private.reset_discipline_ranking_link_v1();
create trigger discipline_rank_link_update_v1 after update on public.parent_links for each row
  when ((old.team_id,old.athlete_id,old.parent_user_id) is distinct from (new.team_id,new.athlete_id,new.parent_user_id))
  execute function private.reset_discipline_ranking_link_v1();

create function private.reset_discipline_ranking_optout_v1()
returns trigger language plpgsql security definer set search_path='' as $$
begin
  if new.visibility in ('excluded','anonymous') then
    perform 1 from public.athletes a where a.team_id=new.team_id and a.id=new.athlete_id for no key update;
    delete from private.discipline_ranking_consents_v1 c where c.team_id=new.team_id and c.athlete_id=new.athlete_id
      and c.user_id=new.user_id;
  end if;
  return null;
end $$;
create trigger discipline_rank_optout_v1 after insert or update on public.training_ranking_preferences for each row
  execute function private.reset_discipline_ranking_optout_v1();

create function public.set_discipline_ranking_consent_v1(
  p_team uuid,p_athlete uuid,p_role text,p_month date,p_discipline text,p_metric text,p_revision bigint,p_allow boolean
) returns void language sql security invoker set search_path='' as $$
  select private.discipline_ranking_consent_v1(p_team,p_athlete,p_role,p_month,p_discipline,p_metric,p_revision,p_allow)
$$;

revoke all on function private.discipline_ranking_eligible_from_v1(uuid,uuid,date),
  private.reset_discipline_ranking_roster_v1(),private.reset_discipline_ranking_member_v1(),
  private.reset_discipline_ranking_link_v1(),private.reset_discipline_ranking_optout_v1(),
  private.discipline_ranking_consent_v1(uuid,uuid,text,date,text,text,bigint,boolean),
  public.set_discipline_ranking_consent_v1(uuid,uuid,text,date,text,text,bigint,boolean) from public,anon,authenticated;
grant execute on function private.discipline_ranking_consent_v1(uuid,uuid,text,date,text,text,bigint,boolean),
  public.set_discipline_ranking_consent_v1(uuid,uuid,text,date,text,text,bigint,boolean) to authenticated;

commit;
