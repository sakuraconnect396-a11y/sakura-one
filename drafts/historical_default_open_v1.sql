alter table private.historical_team_visibility_v1 alter column enabled set default true;

create or replace function private.historical_record_setting_v1(t uuid,v boolean default null) returns boolean
language plpgsql security definer set search_path='' as $$
begin
 if private.historical_record_actor_v1() is null or not private.ranking_coach_v1(t) then raise exception 'Access denied' using errcode='42501'; end if;
 if v is not null then insert into private.historical_team_visibility_v1 values(t,v)
 on conflict(team_id) do update set enabled=excluded.enabled; end if;
 return coalesce((select enabled from private.historical_team_visibility_v1 where team_id=t),true);
end $$;

create or replace function private.historical_record_consent_v1(t uuid,a uuid,v boolean default null,expected text default null)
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
   not coalesce((select enabled from private.historical_team_visibility_v1 where team_id=t),true)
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
 return jsonb_build_object('active',coalesce(is_active,false),'allowed',allowed,'team_enabled',coalesce((select enabled from private.historical_team_visibility_v1 where team_id=t),true),'snapshot',case when is_active then s else null end,
 'record_count',case when is_active then n else null end,'display_name',case when is_active then (select name from public.athletes where team_id=t and id=a) else null end,
 'records',coalesce(data,'[]'::jsonb));
end $$;

create or replace function private.historical_record_rows_v1(t uuid,ev text,un text)
returns table("position" bigint,display_name text,result_value numeric,result_unit text,result_date date)
language plpgsql stable security definer set search_path='' as $$
begin
 if private.historical_record_actor_v1() is null or not (private.ranking_coach_v1(t) or private.ranking_active_athlete_v1(t))
 or not coalesce((select enabled from private.historical_team_visibility_v1 where team_id=t),true)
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

create or replace function private.historical_record_options_v1(t uuid)
returns table(event text,result_unit text)
language plpgsql stable security definer set search_path='' as $$
begin
 if private.historical_record_actor_v1() is null or not (private.ranking_coach_v1(t) or private.ranking_active_athlete_v1(t))
 or not coalesce((select enabled from private.historical_team_visibility_v1 where team_id=t),true)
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
