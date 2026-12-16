-- Same test for PGlite and the restored native catalog. Every change is rolled back.
begin;
insert into public.team_members(team_id,user_id,role)
values ('00000000-0000-0000-0000-000000000002','10000000-0000-0000-0000-000000000003','parent');
insert into public.athletes(id,team_id,name,status) values
 ('20000000-0000-0000-0000-000000000092','00000000-0000-0000-0000-000000000001','Fixture sibling','paused'),
 ('20000000-0000-0000-0000-000000000093','00000000-0000-0000-0000-000000000002','Fixture other team','active');
insert into public.parent_links(team_id,athlete_id,parent_user_id) values
 ('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000092','10000000-0000-0000-0000-000000000003'),
 ('00000000-0000-0000-0000-000000000002','20000000-0000-0000-0000-000000000093','10000000-0000-0000-0000-000000000003');

set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000002';
do $$
begin
 if not exists(select from public.team_events where id='70000000-0000-0000-0000-000000000002')
    or not exists(select from public.competition_records) then
  raise exception 'Enrolled athlete lost legacy reads';
 end if;
end $$;
reset role;

set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
do $$
declare
 t constant uuid := '00000000-0000-0000-0000-000000000001';
 a constant uuid := '20000000-0000-0000-0000-000000000001';
begin
 perform private.rehearse_former_athlete_exit_v1(t,a,'graduated',
 '92000000-0000-0000-0000-000000000092',private.former_athlete_exit_preview_v1(t,a,'graduated'));
end $$;

set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000002';
do $$
declare
 t constant uuid := '00000000-0000-0000-0000-000000000001';
 a constant uuid := '20000000-0000-0000-0000-000000000001';
begin
 if public.is_team_member(t) or exists(select from public.team_events where team_id=t)
    or exists(select from public.competition_records where team_id=t)
    or exists(select from public.teams where id=t)
    or not exists(select from public.team_members where team_id=t and user_id=auth.uid())
    or jsonb_array_length(public.former_athlete_archive_v1('diary',t,a))=0
    or jsonb_array_length(public.former_athlete_archive_v1('competition',t,a))=0 then
  raise exception 'Graduate legacy access or private archive mismatch';
 end if;
end $$;

set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$
declare t constant uuid := '00000000-0000-0000-0000-000000000001';
begin
 if not public.is_team_member(t) or not exists(select from public.team_events where team_id=t)
    or exists(select from public.competition_records where team_id=t) then
  raise exception 'Guardian with paused sibling lost team access or retained graduate access';
 end if;
end $$;
reset role;

set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
do $$
declare
 t constant uuid := '00000000-0000-0000-0000-000000000001';
 a constant uuid := '20000000-0000-0000-0000-000000000092';
begin
 perform private.rehearse_former_athlete_exit_v1(t,a,'withdrawn',
 '92000000-0000-0000-0000-000000000093',private.former_athlete_exit_preview_v1(t,a,'withdrawn'));
end $$;

set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$
declare
 t constant uuid := '00000000-0000-0000-0000-000000000001';
 other_team constant uuid := '00000000-0000-0000-0000-000000000002';
begin
 if public.is_team_member(t) or exists(select from public.team_events where team_id=t)
    or not public.is_team_member(other_team) or not exists(select from public.teams where id=other_team) then
  raise exception 'Guardian team permission not independently revoked';
 end if;
end $$;

set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
do $$
declare t constant uuid := '00000000-0000-0000-0000-000000000001';
begin
 if not public.is_team_member(t) or not exists(select from public.team_events where team_id=t)
    or not exists(select from public.competition_records where team_id=t) then
  raise exception 'Coach lost historical team records';
 end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000005';
do $$
begin
 if public.is_team_member('00000000-0000-0000-0000-000000000001')
    or exists(select from public.team_events where team_id='00000000-0000-0000-0000-000000000001') then
  raise exception 'Other team can read team-wide records';
 end if;
end $$;

reset role;
do $$
begin
 if has_function_privilege('anon','public.is_team_member(uuid)','execute')
    or not has_function_privilege('authenticated','public.is_team_member(uuid)','execute') then
  raise exception 'Legacy team predicate grants changed';
 end if;
end $$;
rollback;
