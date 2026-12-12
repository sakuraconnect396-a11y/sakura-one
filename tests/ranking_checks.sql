-- Synthetic IDs, no real member data.
insert into public.teams values ('10000000-0000-0000-0000-000000000001'),('10000000-0000-0000-0000-000000000002');
insert into public.athletes(team_id,id,user_id,status,name,grade,competition_category)
select '10000000-0000-0000-0000-000000000001',('20000000-0000-0000-0000-00000000000'||i)::uuid,('30000000-0000-0000-0000-00000000000'||i)::uuid,'active','Fixture '||i,'中学１年',case when i=4 then 'female' else 'male' end from generate_series(1,4) i;
insert into public.team_members select team_id,user_id,'athlete' from public.athletes;
insert into public.team_members values ('10000000-0000-0000-0000-000000000002','30000000-0000-0000-0000-000000000009','athlete');
insert into public.training_ranking_preferences(team_id,athlete_id,user_id,visibility) select team_id,id,user_id,case when name='Fixture 1' then 'anonymous' when name='Fixture 4' then 'excluded' else 'named' end from public.athletes;
insert into public.training_logs(team_id,athlete_id,log_date,distance_km) select team_id,id,'2026-12-01',10 from public.athletes;
set role authenticated;
select set_config('request.jwt.claim.sub','30000000-0000-0000-0000-000000000001',false);
do $$ declare n integer; begin
 select count(*) into n from public.shared_distance_ranking('10000000-0000-0000-0000-000000000001','2026-12-01','2026-12-31','junior','male',null);
 if n<>0 then raise exception 'small named group must be suppressed, got %',n; end if;
 if exists(select 1 from public.shared_distance_ranking('10000000-0000-0000-0000-000000000001','2026-12-01','2026-12-31','all','all',null) where display_name in ('Fixture 1','Fixture 4') or rank<>1) then raise exception 'privacy or tie failure'; end if;
 if exists(select 1 from public.shared_distance_ranking('10000000-0000-0000-0000-000000000001','2026-12-01','2026-12-31','all','all',null) where display_name='匿名') then raise exception 'anonymous individual row exposed'; end if;
 begin perform public.shared_distance_ranking('10000000-0000-0000-0000-000000000002','2026-12-01','2026-12-31','all','all',null); raise exception 'cross-team access unexpectedly allowed'; exception when insufficient_privilege then null; end;
end $$;
reset role;
-- Explicitly opt in to named sharing to exercise positive ranking results.
update public.training_ranking_preferences set visibility='named' where user_id='30000000-0000-0000-0000-000000000001';
-- Verify actual log location rather than athlete affiliation.
insert into public.team_locations(id,team_id,name) values
('50000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000001','Fixture East'),
('50000000-0000-0000-0000-000000000002','10000000-0000-0000-0000-000000000001','Fixture West'),
('50000000-0000-0000-0000-000000000003','10000000-0000-0000-0000-000000000001','Fixture Central');
insert into public.athlete_locations(team_id,athlete_id,location_id)
select a.team_id,a.id,l.id from public.athletes a join public.team_locations l on l.team_id=a.team_id;
insert into public.training_logs(team_id,athlete_id,log_date,distance_km,location_id)
select a.team_id,a.id,'2026-12-02',case l.name when 'Fixture East' then 3 when 'Fixture West' then 7 else 5 end,l.id
from public.athletes a join public.team_locations l on l.team_id=a.team_id;
set role authenticated;
do $$ declare t uuid:='10000000-0000-0000-0000-000000000001'; e uuid:='50000000-0000-0000-0000-000000000001'; w uuid:='50000000-0000-0000-0000-000000000002';
begin
 if (select count(*) from public.shared_distance_ranking(t,'2026-12-01','2026-12-31','all','all',e))<>3 or exists(select 1 from public.shared_distance_ranking(t,'2026-12-01','2026-12-31','all','all',e) where distance_km<>3) then raise exception 'east location total incorrect'; end if;
 if (select count(*) from public.shared_distance_ranking(t,'2026-12-01','2026-12-31','all','all',w))<>3 or exists(select 1 from public.shared_distance_ranking(t,'2026-12-01','2026-12-31','all','all',w) where distance_km<>7) then raise exception 'west location total incorrect'; end if;
 if (select count(*) from public.shared_distance_ranking(t,'2026-12-01','2026-12-31','all','all','50000000-0000-0000-0000-000000000003'))<>3 or exists(select 1 from public.shared_distance_ranking(t,'2026-12-01','2026-12-31','all','all','50000000-0000-0000-0000-000000000003') where distance_km<>5) then raise exception 'central location total incorrect'; end if;
 if (select count(*) from public.shared_distance_ranking(t,'2026-12-01','2026-12-31','all','all',null))<>3 or exists(select 1 from public.shared_distance_ranking(t,'2026-12-01','2026-12-31','all','all',null) where distance_km<>25) then raise exception 'all locations double counted or omitted unassigned logs'; end if;
end $$;
reset role;
-- Verify location affiliation is not visible to unrelated members.
insert into public.team_members values
('10000000-0000-0000-0000-000000000001','30000000-0000-0000-0000-000000000006','parent'),
('10000000-0000-0000-0000-000000000001','30000000-0000-0000-0000-000000000007','coach'),
('10000000-0000-0000-0000-000000000001','30000000-0000-0000-0000-000000000008','parent');
insert into public.parent_links values ('10000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','30000000-0000-0000-0000-000000000006');
set role authenticated;
select set_config('request.jwt.claim.sub','30000000-0000-0000-0000-000000000001',false);
do $$ begin
 if (select count(*) from public.athlete_locations)<>3 or exists(select 1 from public.athlete_locations where athlete_id<>'20000000-0000-0000-0000-000000000001') then raise exception 'athlete affiliation leak'; end if;
end $$;
select set_config('request.jwt.claim.sub','30000000-0000-0000-0000-000000000006',false);
do $$ begin
 if (select count(*) from public.athlete_locations)<>3 or exists(select 1 from public.athlete_locations where athlete_id<>'20000000-0000-0000-0000-000000000001') then raise exception 'parent affiliation leak'; end if;
end $$;
select set_config('request.jwt.claim.sub','30000000-0000-0000-0000-000000000007',false);
do $$ begin
 if (select count(*) from public.athlete_locations)<>12 then raise exception 'coach affiliation visibility'; end if;
end $$;
select set_config('request.jwt.claim.sub','30000000-0000-0000-0000-000000000008',false);
do $$ begin
 if exists(select 1 from public.athlete_locations) then raise exception 'unlinked parent affiliation leak'; end if;
end $$;
select set_config('request.jwt.claim.sub','30000000-0000-0000-0000-000000000009',false);
do $$ begin
 if exists(select 1 from public.athlete_locations) then raise exception 'cross-team affiliation leak'; end if;
end $$;
reset role;
select set_config('request.jwt.claim.sub','30000000-0000-0000-0000-000000000001',false);
delete from public.team_members where user_id='30000000-0000-0000-0000-000000000001';
set role authenticated;
do $$ begin
 begin perform public.shared_distance_ranking('10000000-0000-0000-0000-000000000001','2026-12-01','2026-12-31','all','all',null); raise exception 'revoked access unexpectedly allowed'; exception when insufficient_privilege then null; end;
end $$;
reset role;
set role anon;
do $$ begin
 begin perform public.shared_distance_ranking('10000000-0000-0000-0000-000000000001','2026-12-01','2026-12-31','all','all',null); raise exception 'anonymous access unexpectedly allowed'; exception when insufficient_privilege then null; end;
end $$;
reset role;

-- Production membership supports multiple roles. Revocation must invalidate consent
-- even if another role survives, and rejoining must not restore old consent.
do $$begin
 if exists(select 1 from public.training_ranking_preferences where user_id='30000000-0000-0000-0000-000000000001') then raise exception 'revoked consent retained'; end if;
end $$;
insert into public.team_members values ('10000000-0000-0000-0000-000000000001','30000000-0000-0000-0000-000000000001','athlete');
set role authenticated;
select set_config('request.jwt.claim.sub','30000000-0000-0000-0000-000000000001',false);
do $$begin
 if exists(select 1 from public.training_ranking_preferences) then raise exception 'old consent restored on rejoin'; end if;
 insert into public.training_ranking_preferences(team_id,athlete_id,visibility) values ('10000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','named');
end $$;
reset role;
insert into public.team_members values ('10000000-0000-0000-0000-000000000001','30000000-0000-0000-0000-000000000001','coach');
delete from public.team_members where team_id='10000000-0000-0000-0000-000000000001' and user_id='30000000-0000-0000-0000-000000000001' and role='athlete';
do $$begin
 if exists(select 1 from public.training_ranking_preferences where user_id='30000000-0000-0000-0000-000000000001') then raise exception 'consent retained after partial role revocation'; end if;
 if not exists(select 1 from public.team_members where user_id='30000000-0000-0000-0000-000000000001' and role='coach') then raise exception 'unrelated role removed'; end if;
end $$;
