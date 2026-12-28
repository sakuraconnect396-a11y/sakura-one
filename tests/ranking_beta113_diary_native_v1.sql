-- Native reconciled fixture only: verify the real diary guard survives.
set local role authenticated;
select set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000003',true);
do $parent$ begin
 if exists(select 1 from public.training_logs where team_id='00000000-0000-0000-0000-000000000001') then
  raise exception 'Ranking consent unexpectedly discloses diary';
 end if;
end $parent$;
reset role;
insert into public.diary_parent_grants(team_id,athlete_id,owner_id) values
 ('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000002');
set local role authenticated;
select set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000003',true);
do $parent$ begin
 if (select count(*) from public.training_logs where team_id='00000000-0000-0000-0000-000000000001')<>1 then
  raise exception 'Existing explicit parent diary permission not preserved';
 end if;
end $parent$;
select set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000001',true);
do $coach$ begin
 perform public.ranking_set_visibility_v1('00000000-0000-0000-0000-000000000001','distance',false);
end $coach$;
select set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000003',true);
do $parent$ begin
 if (select count(*) from public.training_logs where team_id='00000000-0000-0000-0000-000000000001')<>1 then
  raise exception 'Disabling ranking destroyed diary permission';
 end if;
end $parent$;
reset role;
