begin;
create table public.club_inventory_044 (
 id uuid primary key default gen_random_uuid(),
 team_id uuid not null references public.teams(id),
 kind text not null check(kind in ('wear','merchandise','equipment')),
 name text not null check(length(btrim(name)) between 1 and 100),
 variant text not null default '' check(length(variant)<=80),
 stock integer not null default 0 check(stock>=0),
 unique(team_id,kind,name,variant),
 unique(team_id,id)
);
create table public.club_inventory_movements_044 (
 team_id uuid not null,
 item_id uuid not null,
 operation_id uuid not null,
 quantity integer not null check(quantity between -100000 and 100000 and quantity<>0),
 reason text not null check(reason in ('receipt','sale','issue','return','correction')),
 recorded_at timestamptz not null default clock_timestamp(),
 primary key(team_id,item_id,operation_id),
 foreign key(team_id,item_id) references public.club_inventory_044(team_id,id),
 check ((reason not in ('receipt','return') or quantity>0) and
        (reason not in ('sale','issue') or quantity<0))
);
alter table public.club_inventory_044 enable row level security;
alter table public.club_inventory_movements_044 enable row level security;
revoke all on public.club_inventory_044,public.club_inventory_movements_044 from public,anon,authenticated;
grant select on public.club_inventory_044,public.club_inventory_movements_044 to authenticated;
grant insert(team_id,kind,name,variant) on public.club_inventory_044 to authenticated;
create policy club_inventory_coach_044 on public.club_inventory_044 for all to authenticated
 using(public.is_team_coach(team_id) and private.trial_club_042(team_id))
 with check(public.is_team_coach(team_id) and private.trial_club_042(team_id));
create policy club_inventory_history_044 on public.club_inventory_movements_044 for select to authenticated
 using(public.is_team_coach(team_id) and private.trial_club_042(team_id));

create function public.record_club_inventory_044(t uuid,i uuid,o uuid,q integer,r text) returns integer
language plpgsql security definer set search_path='' as $$
declare balance integer; prior public.club_inventory_movements_044%rowtype;
begin
 if not coalesce(public.is_team_coach(t) and private.trial_club_042(t),false) then
  raise exception 'Forbidden' using errcode='42501';
 end if;
 select stock into balance from public.club_inventory_044 where team_id=t and id=i for update;
 if not found then raise exception 'Item unavailable' using errcode='22023'; end if;
 select * into prior from public.club_inventory_movements_044 where team_id=t and item_id=i and operation_id=o;
 if found then
  if (prior.quantity,prior.reason) is distinct from (q,r) then
   raise exception 'Operation already used with different values' using errcode='22023';
  end if;
  return balance;
 end if;
 if not coalesce(q between -100000 and 100000 and q<>0,false)
    or balance::bigint+q not between 0 and 2147483647 then
  raise exception 'Invalid quantity or insufficient stock' using errcode='22023';
 end if;
 insert into public.club_inventory_movements_044(team_id,item_id,operation_id,quantity,reason)
 values(t,i,o,q,r);
 update public.club_inventory_044 set stock=balance+q where team_id=t and id=i;
 return balance+q;
end $$;
revoke all on function public.record_club_inventory_044(uuid,uuid,uuid,integer,text) from public,anon,authenticated;
grant execute on function public.record_club_inventory_044(uuid,uuid,uuid,integer,text) to authenticated;
commit;
