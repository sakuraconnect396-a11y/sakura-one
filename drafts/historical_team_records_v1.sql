-- Candidate only; do not apply to the live beta until exact catalogue, lifecycle
-- ordering, UI consent/readback and native RLS tests have been verified.
-- No legacy RPC changes. No existing row gets permission by migration.
begin;
create table private.historical_team_visibility_v1(
 team_id uuid primary key references public.teams(id),
 enabled boolean not null default false
);
create table private.historical_record_consents_v1(
 team_id uuid not null, athlete_id uuid not null, actor_id uuid not null,
 snapshot text not null check(length(snapshot)=64),
 primary key(team_id,athlete_id,actor_id),
 foreign key(team_id,athlete_id) references public.athletes(team_id,id) on delete cascade
);
create table private.historical_record_departure_v1(
 team_id uuid not null, athlete_id uuid not null, athlete_account uuid not null,
 participants uuid[] not null check(cardinality(participants)>1),
 snapshot text not null check(length(snapshot)=64),
 status text not null check(status in ('graduated','withdrawn')),
 primary key(team_id,athlete_id),
 foreign key(team_id,athlete_id) references public.athletes(team_id,id) on delete cascade
);
alter table private.historical_team_visibility_v1 enable row level security;
alter table private.historical_record_consents_v1 enable row level security;
alter table private.historical_record_departure_v1 enable row level security;
revoke all on private.historical_team_visibility_v1,private.historical_record_consents_v1,private.historical_record_departure_v1 from public,anon,authenticated;

-- A valid signed JWT is not enough after explicit logout. Use the actual
-- beta Auth session contract independently of any push migration.
create function private.historical_record_actor_v1() returns uuid
language plpgsql stable security definer set search_path='' as $$
declare actor uuid:=auth.uid();sid uuid;
begin
 begin sid:=(auth.jwt()->>'session_id')::uuid;exception when invalid_text_representation then sid:=null;end;
 if actor is null or sid is null or not exists(select 1 from auth.sessions s where s.id=sid and s.user_id=actor and (s.not_after is null or s.not_after>now())) then return null;end if;
 return actor;
end $$;
revoke all on function private.historical_record_actor_v1() from public,anon,authenticated;

-- Exact eligible result set and identity, not mutable grade or notes. The
-- consent page must preview the complete set before accepting this revision.
create function private.historical_record_snapshot_v1(t uuid,a uuid)
returns table(snapshot text,record_count bigint)
language sql stable security definer set search_path='' as $$
 select encode(sha256(convert_to(jsonb_build_array(x.id,x.user_id,x.name,
    coalesce(jsonb_agg(jsonb_build_array(r.id,r.event,r.result_unit,r.result_value,r.competition_date,r.wind)
      order by r.id) filter(where r.id is not null),'[]'::jsonb))::text,'UTF8')),'hex'),
    count(r.id)
 from public.athletes x left join public.competition_records r on r.team_id=x.team_id and r.athlete_id=x.id
  and r.official and r.approval_status='approved' and r.result_unit in ('seconds','meters','points')
  and r.result_value>0 and r.result_value::text not in ('NaN','Infinity','-Infinity')
  and isfinite(r.competition_date)
  and (r.wind is null or (r.wind::text not in ('NaN','Infinity','-Infinity') and r.wind<=2))
  and length(r.event) between 1 and 120
 where x.team_id=t and x.id=a and x.user_id is not null group by x.id,x.user_id,x.name;
$$;
-- No DOB/adult verification exists in the inspected beta schema. Do not infer
-- adulthood from grade. For now require at least one linked current guardian.
-- A later verified adult consent path may relax that independent restriction.
create function private.historical_record_participants_v1(t uuid,a uuid)
returns uuid[] language sql stable security definer set search_path='' as $$
 select case when count(*)>1 and bool_or(p.is_athlete) then array_agg(p.actor order by p.actor) else null end
 from (
  select x.user_id actor,true is_athlete from public.athletes x
  where x.team_id=t and x.id=a and x.status='active' and exists(
    select 1 from public.team_members m where m.team_id=t and m.user_id=x.user_id and m.role='athlete')
  union
  select l.parent_user_id,false from public.parent_links l
  join public.athletes x on x.team_id=l.team_id and x.id=l.athlete_id
  where l.team_id=t and l.athlete_id=a and x.status='active' and l.parent_user_id is distinct from x.user_id
   and exists(select 1 from public.team_members m where m.team_id=t and m.user_id=l.parent_user_id and m.role='parent')
 ) p;
$$;
create function private.historical_record_approved_v1(t uuid,a uuid,actors uuid[],revision text)
returns boolean language sql stable security definer set search_path='' as $$
 select coalesce(cardinality(actors)>1 and revision is not null and not exists(
  select 1 from unnest(actors) actor where not exists(
   select 1 from private.historical_record_consents_v1 c
   where c.team_id=t and c.athlete_id=a and c.actor_id=actor and c.snapshot=revision)),false)
$$;
create function private.historical_record_visible_v1(t uuid,a uuid)
returns boolean language sql stable security definer set search_path='' as $$
 select coalesce(case when x.status='active' then private.historical_record_approved_v1(t,a,
  private.historical_record_participants_v1(t,a),s.snapshot)
 when x.status in ('graduated','withdrawn') and d.status=x.status and d.athlete_account=x.user_id
  and d.snapshot=s.snapshot then private.historical_record_approved_v1(t,a,d.participants,s.snapshot)
 else false end,false)
 from public.athletes x cross join lateral private.historical_record_snapshot_v1(t,a) s
 left join private.historical_record_departure_v1 d on d.team_id=x.team_id and d.athlete_id=x.id
 where x.team_id=t and x.id=a and s.record_count between 1 and 500
$$;

-- Freezing is done only on an authorized actual status transition with all
-- current participants still present. A prior unlink or missing consent
-- deliberately leaves the entry unpublished. Never infer old relationships.
create function private.historical_record_transition_v1() returns trigger
language plpgsql security definer set search_path='' as $$
declare actors uuid[]; rev text; n bigint;
begin
 if old.user_id is not distinct from new.user_id and old.name is not distinct from new.name
  and old.team_id=new.team_id and old.id=new.id and old.status='active'
  and new.status in ('graduated','withdrawn') then
  actors:=private.historical_record_participants_v1(old.team_id,old.id);
  select snapshot,record_count into rev,n from private.historical_record_snapshot_v1(old.team_id,old.id);
  if n between 1 and 500 and private.historical_record_approved_v1(old.team_id,old.id,actors,rev) then
   insert into private.historical_record_departure_v1 values(old.team_id,old.id,old.user_id,actors,rev,new.status);
   return new;
  end if;
 end if;
 delete from private.historical_record_departure_v1 where team_id=old.team_id and athlete_id=old.id;
 delete from private.historical_record_consents_v1 where team_id=old.team_id and athlete_id=old.id;
 return new;
end $$;
create trigger historical_record_transition_v1 before update of status,user_id,name,team_id,id on public.athletes
for each row when(old.status is distinct from new.status or old.user_id is distinct from new.user_id or
 old.name is distinct from new.name or old.team_id is distinct from new.team_id or old.id is distinct from new.id)
execute function private.historical_record_transition_v1();

-- Active family changes invalidate the entire permission set, not just a
-- removed parent's row. Former snapshots retain revocation-only authority.
create function private.historical_record_reset_link_v1() returns trigger
language plpgsql security definer set search_path='' as $$
begin
 -- Serialize every reset against consent's athlete row lock; a concurrent
 -- mutation either commits first or resets any newly saved consent afterward.
 if tg_op='INSERT' then perform 1 from public.athletes a where (a.team_id,a.id)=(new.team_id,new.athlete_id) for update;
 elsif tg_op='DELETE' then perform 1 from public.athletes a where (a.team_id,a.id)=(old.team_id,old.athlete_id) for update;
 else perform 1 from public.athletes a where (a.team_id,a.id) in ((old.team_id,old.athlete_id),(new.team_id,new.athlete_id)) order by a.team_id,a.id for update;end if;
 if tg_op<>'INSERT' then
  delete from private.historical_record_consents_v1 c
   using public.athletes a where (a.team_id,a.id)=(old.team_id,old.athlete_id)
    and a.status='active' and (c.team_id,c.athlete_id)=(a.team_id,a.id);
 end if;
 if tg_op<>'DELETE' then
  -- New linkage after departure invalidates the frozen permission too.
  delete from private.historical_record_consents_v1 where team_id=new.team_id and athlete_id=new.athlete_id;
  delete from private.historical_record_departure_v1 where team_id=new.team_id and athlete_id=new.athlete_id;
 end if;
 return null;
end $$;
create trigger historical_record_reset_link_v1 after insert or update or delete on public.parent_links
for each row execute function private.historical_record_reset_link_v1();
create function private.historical_record_reset_member_v1() returns trigger
language plpgsql security definer set search_path='' as $$
begin
 perform 1 from public.athletes a where a.team_id=old.team_id and a.status='active'
 and (a.user_id=old.user_id or exists(select 1 from public.parent_links l where l.team_id=a.team_id and l.athlete_id=a.id and l.parent_user_id=old.user_id))
 order by a.team_id,a.id for update;
 delete from private.historical_record_consents_v1 c using public.athletes a
 where a.team_id=old.team_id and a.status='active' and (c.team_id,c.athlete_id)=(a.team_id,a.id)
 and (a.user_id=old.user_id or exists(select 1 from public.parent_links l
  where l.team_id=a.team_id and l.athlete_id=a.id and l.parent_user_id=old.user_id));
 return null;
end $$;
create trigger historical_record_reset_member_delete_v1 after delete on public.team_members for each row execute function private.historical_record_reset_member_v1();
create trigger historical_record_reset_member_update_v1 after update on public.team_members for each row
 when(old.team_id is distinct from new.team_id or old.user_id is distinct from new.user_id or old.role is distinct from new.role)
 execute function private.historical_record_reset_member_v1();

-- Do not silently re-publish old consent if a corrected result is later restored.
create function private.historical_record_reset_result_v1() returns trigger
language plpgsql security definer set search_path='' as $$
begin
 if tg_op='UPDATE' and (old.team_id,old.athlete_id,old.id,old.event,old.result_value,old.result_unit,
    old.competition_date,old.wind,old.official,old.approval_status)
  is not distinct from (new.team_id,new.athlete_id,new.id,new.event,new.result_value,new.result_unit,
    new.competition_date,new.wind,new.official,new.approval_status) then return null; end if;
 if tg_op='INSERT' then perform 1 from public.athletes a where (a.team_id,a.id)=(new.team_id,new.athlete_id) for update;
 elsif tg_op='DELETE' then perform 1 from public.athletes a where (a.team_id,a.id)=(old.team_id,old.athlete_id) for update;
 else perform 1 from public.athletes a where (a.team_id,a.id) in ((old.team_id,old.athlete_id),(new.team_id,new.athlete_id)) order by a.team_id,a.id for update;end if;
 if tg_op<>'INSERT' then
  delete from private.historical_record_consents_v1 where team_id=old.team_id and athlete_id=old.athlete_id;
 end if;
 if tg_op<>'DELETE' then
  delete from private.historical_record_consents_v1 where team_id=new.team_id and athlete_id=new.athlete_id;
 end if;
 return null;
end $$;
create trigger historical_record_reset_result_v1 after insert or update or delete on public.competition_records
for each row execute function private.historical_record_reset_result_v1();

create function private.historical_record_setting_v1(t uuid,v boolean default null) returns boolean
language plpgsql security definer set search_path='' as $$
begin
 if private.historical_record_actor_v1() is null or not private.ranking_coach_v1(t) then raise exception 'Access denied' using errcode='42501'; end if;
 if v is not null then insert into private.historical_team_visibility_v1 values(t,v)
 on conflict(team_id) do update set enabled=excluded.enabled; end if;
 return coalesce((select enabled from private.historical_team_visibility_v1 where team_id=t),false);
end $$;

-- Allows private preview only to the current subject/guardian or frozen
-- former participant. Former participants cannot obtain new grants.
create function private.historical_record_consent_v1(t uuid,a uuid,v boolean default null,expected text default null)
returns jsonb language plpgsql security definer set search_path='' as $$
declare actor uuid:=private.historical_record_actor_v1(); actors uuid[]; s text; n bigint; is_active boolean; allowed boolean; data jsonb;
begin
 if actor is null then raise exception 'Access denied' using errcode='42501'; end if;
 select x.status='active' into is_active from public.athletes x where x.team_id=t and x.id=a for update;
 if is_active is true then actors:=private.historical_record_participants_v1(t,a);
 else select d.participants into actors from private.historical_record_departure_v1 d
  join public.athletes x on x.team_id=d.team_id and x.id=d.athlete_id
  where d.team_id=t and d.athlete_id=a and d.athlete_account=x.user_id and d.status=x.status; end if;
 if not coalesce(actor=any(actors),false) then raise exception 'Access denied' using errcode='42501'; end if;
 select snapshot,record_count into s,n from private.historical_record_snapshot_v1(t,a);
 if v is true then
  if is_active is not true or n not between 1 and 500 or s is distinct from expected or
   not exists(select 1 from private.historical_team_visibility_v1 where team_id=t and enabled)
  then raise exception 'Review current records before consent' using errcode='42501'; end if;
  insert into private.historical_record_consents_v1 values(t,a,actor,s)
  on conflict(team_id,athlete_id,actor_id) do update set snapshot=excluded.snapshot;
 elsif v is false then
  delete from private.historical_record_consents_v1 where team_id=t and athlete_id=a and actor_id=actor;
 end if;
 allowed:=exists(select 1 from private.historical_record_consents_v1 where team_id=t and athlete_id=a and actor_id=actor and snapshot=s);
 -- Forward preview only while active. A former participant needs only revoke,
 -- not the other participant's identity or any team data.
 if is_active is true and n between 1 and 500 then
  select jsonb_agg(jsonb_build_object('event',r.event,'unit',r.result_unit,'value',r.result_value,'date',r.competition_date,'wind',r.wind) order by r.id)
   into data from public.competition_records r where r.team_id=t and r.athlete_id=a and r.official and r.approval_status='approved'
   and r.result_unit in ('seconds','meters','points') and r.result_value>0 and r.result_value::text not in ('NaN','Infinity','-Infinity')
   and isfinite(r.competition_date) and (r.wind is null or (r.wind::text not in ('NaN','Infinity','-Infinity') and r.wind<=2))
   and length(r.event) between 1 and 120;
 end if;
 return jsonb_build_object('active',coalesce(is_active,false),'allowed',allowed,'team_enabled',exists(select 1 from private.historical_team_visibility_v1 where team_id=t and enabled),'snapshot',case when is_active then s else null end,
 'record_count',case when is_active then n else null end,'display_name',case when is_active then (select name from public.athletes where team_id=t and id=a) else null end,
 'records',coalesce(data,'[]'::jsonb));
end $$;
create function private.historical_record_rows_v1(t uuid,ev text,un text)
returns table("position" bigint,display_name text,result_value numeric,result_unit text,result_date date)
language plpgsql stable security definer set search_path='' as $$
begin
 if private.historical_record_actor_v1() is null or not (private.ranking_coach_v1(t) or private.ranking_active_athlete_v1(t))
 or not exists(select 1 from private.historical_team_visibility_v1 where team_id=t and enabled)
 then raise exception 'Access denied' using errcode='42501'; end if;
 if ev is null or length(ev) not between 1 and 120 or un is null or un not in ('seconds','meters','points')
 then raise exception 'Invalid event' using errcode='22023'; end if;
 return query with best as (
 select distinct on (r.athlete_id) r.athlete_id,a.name,r.result_value,r.competition_date
 from public.competition_records r join public.athletes a on a.team_id=r.team_id and a.id=r.athlete_id
 where r.team_id=t and r.event=ev and r.result_unit=un and r.official and r.approval_status='approved'
 and r.result_value>0 and r.result_value::text not in ('NaN','Infinity','-Infinity') and isfinite(r.competition_date)
 and (r.wind is null or (r.wind::text not in ('NaN','Infinity','-Infinity') and r.wind<=2))
 and private.historical_record_visible_v1(t,a.id)
 order by r.athlete_id,case when un='seconds' then r.result_value else -r.result_value end,r.competition_date,r.id
 ), ranked as (select rank() over(order by case when un='seconds' then b.result_value else -b.result_value end) pos,b.* from best b)
 select b.pos,b.name,b.result_value,un,b.competition_date from ranked b
 where (private.ranking_coach_v1(t) or (select count(*) from ranked)>=3)
 order by b.pos,b.name,b.athlete_id limit 1000;
end $$;

-- Return only options actually eligible for the same viewer. No probing to
-- discover an individual former athlete or an unconsented result.
create function private.historical_record_options_v1(t uuid)
returns table(event text,result_unit text)
language plpgsql stable security definer set search_path='' as $$
begin
 if private.historical_record_actor_v1() is null or not (private.ranking_coach_v1(t) or private.ranking_active_athlete_v1(t))
 or not exists(select 1 from private.historical_team_visibility_v1 where team_id=t and enabled)
 then raise exception 'Access denied' using errcode='42501'; end if;
 return query select r.event,r.result_unit
 from public.competition_records r
 where r.team_id=t and r.official and r.approval_status='approved'
 and r.result_unit in ('seconds','meters','points') and length(r.event) between 1 and 120
 and r.result_value>0 and r.result_value::text not in ('NaN','Infinity','-Infinity') and isfinite(r.competition_date)
 and (r.wind is null or (r.wind::text not in ('NaN','Infinity','-Infinity') and r.wind<=2))
 and private.historical_record_visible_v1(t,r.athlete_id)
 group by r.event,r.result_unit
 having private.ranking_coach_v1(t) or count(distinct r.athlete_id)>=3
 order by r.event,r.result_unit limit 200;
end $$;
revoke all on function private.historical_record_options_v1(uuid) from public,anon,authenticated;
grant execute on function private.historical_record_options_v1(uuid) to authenticated;
create function public.historical_record_options_v1(t uuid)
returns table(event text,result_unit text)
language sql stable security invoker set search_path='' as $$select * from private.historical_record_options_v1(t)$$;
revoke all on function public.historical_record_options_v1(uuid) from public,anon,authenticated;
grant execute on function public.historical_record_options_v1(uuid) to authenticated;

-- Authoritative private selector for active consent. No coach roster, accounts,
-- guardian identities, other athletes, or cross-team lookup are exposed.
create function private.historical_record_subjects_v1(t uuid)
returns table(athlete_id uuid,display_name text)
language sql stable security definer set search_path='' as $$
 select a.id,a.name from public.athletes a
 where private.historical_record_actor_v1() is not null and a.team_id=t and a.status='active'
 and private.historical_record_actor_v1()=any(private.historical_record_participants_v1(t,a.id))
 order by a.name,a.id limit 101
$$;
revoke all on function private.historical_record_subjects_v1(uuid) from public,anon,authenticated;
grant execute on function private.historical_record_subjects_v1(uuid) to authenticated;
create function public.historical_record_subjects_v1(t uuid)
returns table(athlete_id uuid,display_name text)
language sql stable security invoker set search_path='' as $$select * from private.historical_record_subjects_v1(t)$$;
revoke all on function public.historical_record_subjects_v1(uuid) from public,anon,authenticated;
grant execute on function public.historical_record_subjects_v1(uuid) to authenticated;

create function private.historical_record_departures_v1()
returns table(team_id uuid,athlete_id uuid,team_name text,athlete_name text,allowed boolean)
language sql stable security definer set search_path='' as $$
 select d.team_id,d.athlete_id,t.name,a.name,exists(select 1 from private.historical_record_consents_v1 c
 where c.team_id=d.team_id and c.athlete_id=d.athlete_id and c.actor_id=private.historical_record_actor_v1())
 from private.historical_record_departure_v1 d
 join public.athletes a on a.team_id=d.team_id and a.id=d.athlete_id and a.user_id=d.athlete_account and a.status=d.status
 join public.teams t on t.id=d.team_id
 where private.historical_record_actor_v1() is not null and private.historical_record_actor_v1()=any(d.participants)
 order by d.team_id,d.athlete_id limit 100
$$;
revoke all on function private.historical_record_departures_v1() from public,anon,authenticated;
grant execute on function private.historical_record_departures_v1() to authenticated;
create function public.historical_record_departures_v1()
returns table(team_id uuid,athlete_id uuid,team_name text,athlete_name text,allowed boolean)
language sql stable security invoker set search_path='' as $$select * from private.historical_record_departures_v1()$$;
revoke all on function public.historical_record_departures_v1() from public,anon,authenticated;
grant execute on function public.historical_record_departures_v1() to authenticated;

revoke all on function private.historical_record_snapshot_v1(uuid,uuid),private.historical_record_participants_v1(uuid,uuid),
 private.historical_record_approved_v1(uuid,uuid,uuid[],text),private.historical_record_visible_v1(uuid,uuid),
 private.historical_record_transition_v1(),private.historical_record_reset_link_v1(),private.historical_record_reset_member_v1(),private.historical_record_reset_result_v1(),
 private.historical_record_setting_v1(uuid,boolean),private.historical_record_consent_v1(uuid,uuid,boolean,text),
 private.historical_record_rows_v1(uuid,text,text) from public,anon,authenticated;
grant execute on function private.historical_record_setting_v1(uuid,boolean),private.historical_record_consent_v1(uuid,uuid,boolean,text),
 private.historical_record_rows_v1(uuid,text,text) to authenticated;
create function public.historical_record_setting_v1(t uuid,v boolean default null) returns boolean
language sql security invoker set search_path='' as $$select private.historical_record_setting_v1(t,v)$$;
create function public.historical_record_consent_v1(t uuid,a uuid,v boolean default null,expected text default null) returns jsonb
language sql security invoker set search_path='' as $$select private.historical_record_consent_v1(t,a,v,expected)$$;
create function public.historical_record_rows_v1(t uuid,ev text,un text)
returns table("position" bigint,display_name text,result_value numeric,result_unit text,result_date date)
language sql stable security invoker set search_path='' as $$select * from private.historical_record_rows_v1(t,ev,un)$$;
revoke all on function public.historical_record_setting_v1(uuid,boolean),public.historical_record_consent_v1(uuid,uuid,boolean,text),
 public.historical_record_rows_v1(uuid,text,text) from public,anon,authenticated;
grant execute on function public.historical_record_setting_v1(uuid,boolean),public.historical_record_consent_v1(uuid,uuid,boolean,text),
 public.historical_record_rows_v1(uuid,text,text) to authenticated;
commit;
