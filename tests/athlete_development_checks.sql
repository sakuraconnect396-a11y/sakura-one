begin;
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000002';
insert into public.athlete_goals(team_id,athlete_id,event,unit,target,deadline)
select team_id,id,'100m','seconds',14,'2026-12-31' from public.athletes where user_id=auth.uid();
insert into public.injury_entries(team_id,athlete_id,kind,occurred_on,area,pain,status)
select team_id,id,'athlete','2026-12-11','Fixture private injury',5,'rehab' from public.athletes where user_id=auth.uid();
insert into public.saved_paces(name,distance,seconds,segment) values('Fixture 1500m',1500,270,400);
reset role;
select set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000001',true);
insert into public.meet_standards(team_id,fiscal_year,meet,event,unit,target,region,max_wind,valid_from,valid_through)
select team_id,2026,'Fixture standard','100m','seconds',14,'Fixture region',2,'2026-01-01','2026-12-31' from public.athletes where name='Synthetic A';
update public.competition_records set result_value=13,wind=3 where competition_name='Synthetic A meet';
do $$ begin
 if exists(select 1 from public.development_milestones h
 where h.target_id in (select id from public.athlete_goals where target=14 union all select id from public.meet_standards where meet='Fixture standard')) then raise exception 'Wind-assisted record incorrectly qualified'; end if;
end $$;
update public.competition_records set wind=0 where competition_name='Synthetic A meet';
do $$ begin
 if (select count(*) from public.development_milestones h join public.athlete_goals g on g.id=h.target_id where h.kind='goal' and g.target=14)<>1 or exists(select 1 from public.development_milestones h join public.meet_standards s on s.id=h.target_id where h.kind='standard' and s.meet='Fixture standard')
 then raise exception 'Goal notification or region review gate failed'; end if;
end $$;
set local role authenticated;
insert into public.standard_reviews(team_id,athlete_id,standard_id)
select a.team_id,a.id,s.id from public.athletes a join public.meet_standards s on s.team_id=a.team_id where a.name='Synthetic A' and s.meet='Fixture standard';
reset role;
update public.competition_records set result_value=15 where competition_name='Synthetic A meet';
do $$ begin
 if (select count(*) from public.development_milestones h join public.meet_standards s on s.id=h.target_id where h.kind='standard' and s.meet='Fixture standard')<>1 then raise exception 'Standard history was lost'; end if;
 if (select count(*) from public.notifications where title='大会標準記録を突破しました' and user_id='10000000-0000-0000-0000-000000000003')<>1
 then raise exception 'Linked parent did not receive the notice'; end if;
 if exists(select 1 from public.notifications where title='大会標準記録を突破しました' and user_id='10000000-0000-0000-0000-000000000005')
 then raise exception 'Private milestone notification leaked'; end if;
end $$;

set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000005';
do $$ begin
 if jsonb_array_length(public.read_health_040('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','2026-12-01','2026-12-31',array['injury']))<>0 or exists(select 1 from public.athlete_goals) or exists(select 1 from public.saved_paces) or exists(select 1 from public.development_milestones)
 then raise exception 'Another account accessed private development data'; end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$
declare a record;
begin
 select team_id,id as athlete_id into strict a from public.athletes where name='Synthetic A';
 if not exists(select 1 from jsonb_array_elements(public.read_health_040(a.team_id,a.athlete_id,'2026-12-01','2026-12-31',array['injury'])) x where x->'entry'->>'area'='Fixture private injury')
 then raise exception 'Consented historical injury did not reach parent'; end if;
 if exists(select 1 from public.saved_paces) then raise exception 'Saved pace was exposed'; end if;
 begin
  insert into public.injury_entries(team_id,athlete_id,kind,occurred_on,area,pain,status)
  values(a.team_id,a.athlete_id,'athlete','2026-12-11','Forbidden',4,'training');
  raise exception 'Parent was allowed to write injury notes';
 exception when insufficient_privilege then null;
 end;
end $$;
rollback;
