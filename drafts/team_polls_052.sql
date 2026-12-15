-- Independent team-wide anonymous polls. Never import legacy room polls.
begin;
create schema if not exists private;
revoke create on schema private from public, anon, authenticated;
grant usage on schema private to authenticated;
create table private.team_polls_052 (
  id uuid primary key default gen_random_uuid(),
  team_id uuid not null references public.teams(id),
  title text not null,
  options text[] not null,
  multi boolean not null,
  deadline timestamptz not null,
  closed boolean not null default false,
  created_at timestamptz not null default now()
);
create index team_polls_052_team_order on private.team_polls_052 (team_id,created_at desc,id desc);
create table private.team_ballots_052 (
  poll_id uuid not null references private.team_polls_052(id),
  voter uuid not null references auth.users(id),
  choices integer[] not null,
  primary key (poll_id,voter)
);
alter table private.team_polls_052 enable row level security;
alter table private.team_ballots_052 enable row level security;
revoke all on private.team_polls_052,private.team_ballots_052 from public,anon,authenticated;

create function private.team_poll_access_052(t uuid, u uuid) returns boolean
language sql stable security invoker set search_path='' as $$
  select u is not null and exists (
    select 1 from public.team_members m where m.team_id=t and m.user_id=u and (
      m.role='coach' or (m.role='athlete' and exists (
        select 1 from public.athletes a where a.team_id=t and a.user_id=u and a.status='active'
      )) or (m.role='parent' and exists (
        select 1 from public.parent_links l join public.athletes a on (a.team_id,a.id)=(l.team_id,l.athlete_id)
        where l.team_id=t and l.parent_user_id=u and a.status='active'
      ))
    )
  )
$$;
revoke all on function private.team_poll_access_052(uuid,uuid) from public,anon,authenticated;

create function private.team_poll_create_052(t uuid, ttl text, opts text[], multi boolean, due timestamptz)
returns uuid language plpgsql security definer set search_path='' as $$
declare result uuid; cleaned text[];
begin
  if auth.uid() is null or not coalesce(public.is_team_coach(t),false) then
    raise exception 'Coach access required' using errcode='42501';
  end if;
  if ttl is null or char_length(btrim(ttl)) > 120 or ttl !~ '[^[:space:]　]'
    or opts is null or array_ndims(opts) is distinct from 1 or cardinality(opts) not between 2 and 10
    or multi is null or due is null or not isfinite(due) or due <= clock_timestamp() then
    raise exception 'Invalid poll settings' using errcode='22023';
  end if;
  if exists(select 1 from unnest(opts) s where s is null or char_length(btrim(s)) > 120 or s !~ '[^[:space:]　]') then
    raise exception 'Invalid choice' using errcode='22023';
  end if;
  select array_agg(btrim(label) order by n) into cleaned from unnest(opts) with ordinality a(label,n);
  if (select count(distinct lower(x)) from unnest(cleaned) x) <> cardinality(cleaned) then
    raise exception 'Duplicate choices' using errcode='22023';
  end if;
  insert into private.team_polls_052(team_id,title,options,multi,deadline)
    values(t,btrim(ttl),cleaned,multi,due) returning id into result;
  -- Lock waits can outlive the membership checked at entry.
  if auth.uid() is null or not coalesce(public.is_team_coach(t),false) then
    raise exception 'Coach access required' using errcode='42501';
  end if;
  return result;
end;
$$;

create function private.team_poll_vote_052(t uuid, p uuid, picks integer[]) returns boolean
language plpgsql security definer set search_path='' as $$
declare u uuid:=auth.uid(); row private.team_polls_052%rowtype;
begin
  if not private.team_poll_access_052(t,u) then raise exception 'Membership required' using errcode='42501'; end if;
  select * into row from private.team_polls_052 where team_id=t and id=p for update;
  if not found or row.closed or row.deadline<=clock_timestamp() then
    raise exception 'Poll unavailable or closed' using errcode='22023';
  end if;
  if picks is null or coalesce(array_ndims(picks),1)<>1 or cardinality(picks)>cardinality(row.options)
    or (not row.multi and cardinality(picks)>1)
    or exists(select 1 from unnest(picks) x where x is null or x<1 or x>cardinality(row.options))
    or (select count(distinct x) from unnest(picks) x)<>cardinality(picks) then
    raise exception 'Invalid selections' using errcode='22023';
  end if;
  if cardinality(picks)=0 then
    delete from private.team_ballots_052 where poll_id=p and voter=u;
  else
    insert into private.team_ballots_052(poll_id,voter,choices) values(p,u,picks)
    on conflict(poll_id,voter) do update set choices=excluded.choices;
  end if;
  if not private.team_poll_access_052(t,u) then raise exception 'Membership required' using errcode='42501'; end if;
  return true;
end;
$$;

create function private.team_poll_close_052(t uuid,p uuid) returns boolean
language plpgsql security definer set search_path='' as $$
begin
  if auth.uid() is null or not coalesce(public.is_team_coach(t),false) then
    raise exception 'Coach access required' using errcode='42501';
  end if;
  update private.team_polls_052 set closed=true where id=p and team_id=t;
  if auth.uid() is null or not coalesce(public.is_team_coach(t),false) then
    raise exception 'Coach access required' using errcode='42501';
  end if;
  return found;
end;
$$;

create function private.team_poll_list_052(t uuid, cutoff timestamptz, cursor_id uuid) returns jsonb
language sql stable security definer set search_path='' as $$
  select coalesce(jsonb_agg(jsonb_build_object(
    'id',p.id,'title',p.title,'options',p.options,'multiple',p.multi,'deadline',p.deadline,
    'createdAt',p.created_at,'closed',p.finished,'myChoices',coalesce(mine.choices,'{}'::int[]),
    'totals',case when p.finished and result.total>=3 then result.choices else null end
  ) order by p.created_at desc,p.id desc),'[]'::jsonb)
  from (
    select *,closed or deadline<=statement_timestamp() as finished from private.team_polls_052
    where team_id=t and private.team_poll_access_052(t,auth.uid())
      and ((cutoff is null and cursor_id is null) or (created_at,id)<(cutoff,cursor_id))
    order by created_at desc,id desc limit 31
  ) p
  left join private.team_ballots_052 mine on mine.poll_id=p.id and mine.voter=auth.uid()
  left join lateral (
    select count(*) total,
      (select array_agg((select count(*) from private.team_ballots_052 b
                        where b.poll_id=p.id and n=any(b.choices)) order by n)
       from generate_subscripts(p.options,1) n) choices
    from private.team_ballots_052 b where b.poll_id=p.id
  ) result on p.finished
$$;

create function public.team_poll_create_052(p_team uuid,p_title text,p_options text[],p_multi boolean,p_deadline timestamptz)
returns uuid language sql security invoker set search_path='' as $$
  select private.team_poll_create_052(p_team,p_title,p_options,p_multi,p_deadline)
$$;
create function public.team_poll_vote_052(p_team uuid,p_poll uuid,p_choices integer[]) returns boolean
language sql security invoker set search_path='' as $$
  select private.team_poll_vote_052(p_team,p_poll,p_choices)
$$;
create function public.team_poll_close_052(p_team uuid,p_poll uuid) returns boolean
language sql security invoker set search_path='' as $$
  select private.team_poll_close_052(p_team,p_poll)
$$;
create function public.team_poll_list_052(p_team uuid,p_before timestamptz default null,p_cursor uuid default null)
returns jsonb language sql stable security invoker set search_path='' as $$
  select private.team_poll_list_052(p_team,p_before,p_cursor)
$$;
revoke all on function private.team_poll_create_052(uuid,text,text[],boolean,timestamptz),
  private.team_poll_vote_052(uuid,uuid,integer[]), private.team_poll_close_052(uuid,uuid),
  private.team_poll_list_052(uuid,timestamptz,uuid),
  public.team_poll_create_052(uuid,text,text[],boolean,timestamptz),
  public.team_poll_vote_052(uuid,uuid,integer[]), public.team_poll_close_052(uuid,uuid),
  public.team_poll_list_052(uuid,timestamptz,uuid) from public,anon,authenticated;
grant execute on function private.team_poll_create_052(uuid,text,text[],boolean,timestamptz),
  private.team_poll_vote_052(uuid,uuid,integer[]), private.team_poll_close_052(uuid,uuid),
  private.team_poll_list_052(uuid,timestamptz,uuid),
  public.team_poll_create_052(uuid,text,text[],boolean,timestamptz),
  public.team_poll_vote_052(uuid,uuid,integer[]), public.team_poll_close_052(uuid,uuid),
  public.team_poll_list_052(uuid,timestamptz,uuid) to authenticated;
commit;
