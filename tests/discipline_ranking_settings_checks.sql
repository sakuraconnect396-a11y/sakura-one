-- Disposable synthetic cluster only. Run after ranking_fixture.sql and settings candidate.
insert into public.teams values ('10000000-0000-0000-0000-000000000001'),('10000000-0000-0000-0000-000000000002');
insert into public.team_members
select '10000000-0000-0000-0000-000000000001', ('20000000-0000-0000-0000-00000000000'||n)::uuid, r
from (values (1,'coach'),(2,'athlete'),(3,'parent'),(4,'athlete'),(5,'athlete'),(6,'coach')) v(n,r);
insert into public.team_members values ('10000000-0000-0000-0000-000000000002','20000000-0000-0000-0000-000000000007','coach');
insert into public.athletes (team_id,id,user_id,status,name,event)
select '10000000-0000-0000-0000-000000000001', ('30000000-0000-0000-0000-00000000000'||n)::uuid,
 ('20000000-0000-0000-0000-00000000000'||n)::uuid, 'active', '見本'||n, e
from (values (2,'中長距離'), (4,'投てき'), (5,'中長距離 / 投てき')) v(n,e);
insert into public.parent_links values ('10000000-0000-0000-0000-000000000001',
 '30000000-0000-0000-0000-000000000002','20000000-0000-0000-0000-000000000003');

create function pg_temp.expect_state(p_sql text, p_state text)
returns void language plpgsql security invoker as $$
begin
  execute p_sql;
  raise exception 'Expected SQLSTATE %', p_state;
exception when others then
  if sqlstate <> p_state then raise; end if;
end $$;

-- Per-team/per-discipline defaults and concurrent edit protection.
set role authenticated;
select set_config('request.jwt.claim.sub','20000000-0000-0000-0000-000000000001',false);
do $$
declare t constant uuid := '10000000-0000-0000-0000-000000000001'; b record;
begin
  select * into strict b from public.get_discipline_ranking_settings_v1(t,'middle_long');
  if (b.metric,b.enabled,b.athlete_visible,b.revision) is distinct from ('distance'::text,false,false,0::bigint) then
    raise exception 'wrong defaults'; end if;
  select * into strict b from public.get_discipline_ranking_settings_v1(t,'throws');
  if b.metric <> 'days' or b.enabled or b.athlete_visible then raise exception 'other event defaults'; end if;
  perform pg_temp.expect_state(format('select public.get_discipline_ranking_settings_v1(%L,%L)',t,'unmapped'),'22023');
  perform pg_temp.expect_state(format('select public.save_discipline_ranking_settings_v1(%L,%L,%L,true,true,0)',t,'throws','weight_kg'),'22023');
  perform pg_temp.expect_state(format('select public.save_discipline_ranking_settings_v1(%L,%L,%L,true,true,0)',t,'throws','distance'),'22023');
  perform pg_temp.expect_state(format('select public.save_discipline_ranking_settings_v1(%L,%L,%L,true,true,0)',t,'throws','duration'),'22023');
  perform pg_temp.expect_state(format('select public.save_discipline_ranking_settings_v1(%L,%L,%L,false,true,0)',t,'throws','days'),'22023');
  select * into strict b from public.save_discipline_ranking_settings_v1(t,'middle_long','distance',true,false,0);
  if b.revision <> 1 or b.athlete_visible or not b.enabled then raise exception 'coach-only save'; end if;
end $$;
select set_config('request.jwt.claim.sub','20000000-0000-0000-0000-000000000002',false);
do $$
declare t constant uuid := '10000000-0000-0000-0000-000000000001';
begin
  if exists(select 1 from public.get_own_discipline_ranking_board_v1(t)) then raise exception 'coach-only board visible'; end if;
  perform pg_temp.expect_state(format('select public.get_discipline_ranking_settings_v1(%L,%L)',t,'middle_long'),'42501');
  perform pg_temp.expect_state(format('select public.save_discipline_ranking_settings_v1(%L,%L,%L,true,true,1)',t,'middle_long','distance'),'42501');
  perform pg_temp.expect_state(format('select private.save_discipline_ranking_settings_v1(%L,%L,%L,true,true,1)',t,'middle_long','distance'),'42501');
  perform pg_temp.expect_state('select * from private.discipline_ranking_boards_v1','42501');
end $$;
select set_config('request.jwt.claim.sub','20000000-0000-0000-0000-000000000006',false);
do $$
declare t constant uuid := '10000000-0000-0000-0000-000000000001'; b record;
begin
  perform pg_temp.expect_state(format('select public.save_discipline_ranking_settings_v1(%L,%L,%L,true,true,0)',t,'middle_long','distance'),'40001');
  select * into strict b from public.save_discipline_ranking_settings_v1(t,'middle_long','distance',true,true,1);
  if b.revision <> 2 or not b.athlete_visible then raise exception 'coach publish setting not saved'; end if;
  perform pg_temp.expect_state(format('select public.save_discipline_ranking_settings_v1(%L,%L,%L,true,false,1)',t,'middle_long','days'),'40001');
end $$;
-- Positive athlete lookup, different discipline and unknown/mixed legacy events.
do $$
declare t constant uuid := '10000000-0000-0000-0000-000000000001'; b record; u text;
begin
  perform set_config('request.jwt.claim.sub','20000000-0000-0000-0000-000000000002',false);
  select * into strict b from public.get_own_discipline_ranking_board_v1(t);
  if (b.discipline,b.metric,b.revision) is distinct from ('middle_long'::text,'distance'::text,2::bigint) then
    raise exception 'wrong athlete board'; end if;
  perform pg_temp.expect_state('select public.get_own_discipline_ranking_board_v1(''10000000-0000-0000-0000-000000000002'')','42501');
  foreach u in array array['4','5'] loop
    perform set_config('request.jwt.claim.sub','20000000-0000-0000-0000-00000000000'||u,false);
    if exists(select 1 from public.get_own_discipline_ranking_board_v1(t)) then raise exception 'different or unmapped discipline visible'; end if;
  end loop;
  foreach u in array array['3','7','1'] loop
    perform set_config('request.jwt.claim.sub','20000000-0000-0000-0000-00000000000'||u,false);
    perform pg_temp.expect_state(format('select public.get_own_discipline_ranking_board_v1(%L)',t),'42501');
    if u<>'1' then
      perform pg_temp.expect_state(format('select public.get_discipline_ranking_settings_v1(%L,%L)',t,'middle_long'),'42501');
      perform pg_temp.expect_state(format('select public.save_discipline_ranking_settings_v1(%L,%L,%L,true,true,2)',t,'middle_long','distance'),'42501');
    end if;
  end loop;
end $$;

reset role;
insert into public.athletes(team_id,id,user_id,status,name,event)
values ('10000000-0000-0000-0000-000000000001','30000000-0000-0000-0000-000000000008',
 '20000000-0000-0000-0000-000000000002','active','重複見本','中長距離');
set role authenticated;
select set_config('request.jwt.claim.sub','20000000-0000-0000-0000-000000000002',false);
do $$ begin
  if exists(select 1 from public.get_own_discipline_ranking_board_v1('10000000-0000-0000-0000-000000000001')) then
    raise exception 'ambiguous athlete identity produced a board'; end if;
end $$;
reset role;
delete from public.athletes where id='30000000-0000-0000-0000-000000000008';
update public.athletes set status='paused' where id='30000000-0000-0000-0000-000000000002';
set role authenticated;
do $$ begin
  if exists(select 1 from public.get_own_discipline_ranking_board_v1('10000000-0000-0000-0000-000000000001')) then
    raise exception 'paused identity produced a board'; end if;
end $$;
reset role;
update public.athletes set status='active' where id='30000000-0000-0000-0000-000000000002';
delete from public.team_members where user_id='20000000-0000-0000-0000-000000000002' and role='athlete';
delete from public.team_members where user_id='20000000-0000-0000-0000-000000000006' and role='coach';
set role authenticated;
do $$ begin
  perform pg_temp.expect_state('select public.get_own_discipline_ranking_board_v1(''10000000-0000-0000-0000-000000000001'')','42501');
  perform set_config('request.jwt.claim.sub','20000000-0000-0000-0000-000000000006',false);
  perform pg_temp.expect_state('select public.save_discipline_ranking_settings_v1(''10000000-0000-0000-0000-000000000001'',''middle_long'',''distance'',true,true,2)','42501');
  perform set_config('request.jwt.claim.sub','20000000-0000-0000-0000-000000000001',false);
  perform public.save_discipline_ranking_settings_v1('10000000-0000-0000-0000-000000000001','middle_long','distance',false,false,2);
end $$;
reset role;
insert into public.team_members values ('10000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000002','athlete');
set role authenticated;
select set_config('request.jwt.claim.sub','20000000-0000-0000-0000-000000000002',false);
do $$ begin
  if exists(select 1 from public.get_own_discipline_ranking_board_v1('10000000-0000-0000-0000-000000000001')) then
    raise exception 'disabled board still visible'; end if;
end $$;
reset role;
set role anon;
do $$ begin
  perform pg_temp.expect_state('select public.get_own_discipline_ranking_board_v1(''10000000-0000-0000-0000-000000000001'')','42501');
end $$;
reset role;
