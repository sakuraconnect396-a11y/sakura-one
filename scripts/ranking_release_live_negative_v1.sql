-- App-role fail-closed sentinel within the same candidate transaction.
-- No application rows created, selected, or changed; only synthetic
-- non-member claims test authorization paths. A failure aborts the migration.
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000000',true);
select set_config('request.jwt.claims','{"sub":"00000000-0000-0000-0000-000000000000","role":"authenticated"}',true);
do $ranking_live_auth$
declare fake uuid := '00000000-0000-0000-0000-000000000000'; rel text;
begin
 if auth.uid() is distinct from fake or current_user <> 'authenticated' then
  raise exception 'Ranking authentication sentinel failed';
 end if;
 foreach rel in array array['training_logs','athletes','parent_links','competition_records','team_ranking_visibility_v1','team_ranking_consent_v1'] loop
  if not row_security_active(('public.'||rel)::regclass) then raise exception 'RLS inactive: %',rel;end if;
 end loop;
 begin perform public.ranking_read_settings_v1(fake);raise exception 'Unknown member can read ranking settings';exception when insufficient_privilege then null;end;
 begin perform public.ranking_set_visibility_v1(fake,'distance',true);raise exception 'Unknown member can modify ranking';exception when insufficient_privilege then null;end;
 begin perform public.ranking_read_rows_v1(fake,'distance','2026-12-01','2026-12-31');raise exception 'Unknown member can read ranking';exception when insufficient_privilege then null;end;
 begin perform public.ranking_own_consent_v1(fake,fake,'distance',true);raise exception 'Unknown member can save consent';exception when insufficient_privilege then null;end;
 begin perform 1 from public.team_ranking_consent_v1;raise exception 'Direct consent table access';exception when insufficient_privilege then null;end;
 begin perform public.shared_distance_ranking(fake,'2026-12-01','2026-12-31','all','all',null);raise exception 'Legacy public ranking not disabled';exception when insufficient_privilege then null;end;
end $ranking_live_auth$;
reset role;
set local role anon;
select set_config('request.jwt.claim.sub','',true);
select set_config('request.jwt.claims','{"role":"anon"}',true);
do $ranking_live_anon$
begin
 if auth.uid() is not null or current_user <> 'anon' then raise exception 'Anonymous identity not empty';end if;
 begin perform public.ranking_read_settings_v1('00000000-0000-0000-0000-000000000000');raise exception 'Anonymous ranking access';exception when insufficient_privilege then null;end;
end $ranking_live_anon$;
reset role;
do $ranking_initial_state$
begin
 if exists(select 1 from public.team_ranking_visibility_v1) or exists(select 1 from public.team_ranking_consent_v1) then
  raise exception 'Initial ranking tables must be empty';
 end if;
end $ranking_initial_state$;
