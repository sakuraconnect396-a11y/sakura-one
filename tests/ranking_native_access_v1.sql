-- Fictional users from recovery_existing_rows.sql. Native PostgreSQL role
-- enforcement, not a real Auth/JWT/PostgREST service.
set local role authenticated;
select set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000001',true);
do $coach$
declare t uuid:='00000000-0000-0000-0000-000000000001';
begin
 if (select count(*) from public.ranking_read_settings_v1(t)) < 2
 or exists(select 1 from public.ranking_read_settings_v1(t) where enabled) then
  raise exception 'Initial ranking must be hidden';
 end if;
 if (select count(*) from public.training_logs where team_id=t)<>3 then
  raise exception 'Existing coach diary access broken';
 end if;
 if (select count(*) from public.preview_training_metric_ranking(t,'30000000-0000-0000-0000-000000000001',array(select id from public.athletes where team_id=t),'2026-12-01','2027-01-01'))<>3
 or (select count(*) from public.preview_training_venue_ranking_052(t,'30000000-0000-0000-0000-000000000001',array(select id from public.athletes where team_id=t),'2026-12-01','2027-01-01','80000000-0000-0000-0000-000000000001'))<>2 then raise exception 'Existing coach ranking changed';end if;
 perform public.ranking_set_visibility_v1(t,'distance',true);
end $coach$;
select set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000002',true);
do $athlete$
declare t uuid:='00000000-0000-0000-0000-000000000001';a uuid:='20000000-0000-0000-0000-000000000001';
begin
 if (select count(*) from public.ranking_read_settings_v1(t))<>1 then raise exception 'Unexpected setting';end if;
 begin perform public.ranking_set_visibility_v1(t,'distance',false);raise exception 'Athlete modified settings';exception when insufficient_privilege then null;end;
 begin perform public.shared_distance_ranking(t,'2026-12-01','2026-12-31','all','all',null);raise exception 'Old public API exposed';exception when insufficient_privilege then null;end;
 begin perform private.shared_distance_ranking(t,'2026-12-01','2026-12-31','all','all',null);raise exception 'Old private API exposed';exception when insufficient_privilege then null;end;
 begin perform 1 from public.team_ranking_consent_v1;raise exception 'Consent table exposed';exception when insufficient_privilege then null;end;
 if not public.ranking_own_consent_v1(t,a,'distance',true) then raise exception 'Consent save failed';end if;
 if exists(select 1 from public.ranking_read_rows_v1(t,'distance','2026-12-01','2026-12-31')) then raise exception 'Small group disclosed';end if;
end $athlete$;
select set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000004',true);
select public.ranking_own_consent_v1('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000004','distance',true);
select set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000006',true);
select public.ranking_own_consent_v1('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000006','distance',true);
do $waiting_parent$ begin
 if exists(select 1 from public.ranking_read_rows_v1('00000000-0000-0000-0000-000000000001','distance','2026-12-01','2026-12-31')) then raise exception 'Missing linked parent consent ignored';end if;
end $waiting_parent$;
select set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000003',true);
do $parent$
declare t uuid:='00000000-0000-0000-0000-000000000001';a uuid:='20000000-0000-0000-0000-000000000001';
begin
 if not public.ranking_own_consent_v1(t,a,'distance',true) then raise exception 'Parent consent failed';end if;
 begin perform public.ranking_read_rows_v1(t,'distance','2026-12-01','2026-12-31');raise exception 'Parent ranking disclosed';exception when insufficient_privilege then null;end;
end $parent$;
select set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000004',true);
do $visible$
declare t uuid:='00000000-0000-0000-0000-000000000001';
begin
 if (select count(*) from public.ranking_read_rows_v1(t,'distance','2026-12-01','2026-12-31'))<>3
 or (select count(*) from public.ranking_read_rows_v1(t,'distance','2026-12-01','2026-12-31') where "position"=1 and result_value=8.25)<>2 then raise exception 'Expected three athletes with two tied first';end if;
end $visible$;
select set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000005',true);
do $outsider$ begin
 begin perform public.ranking_read_settings_v1('00000000-0000-0000-0000-000000000001');raise exception 'Other team disclosed';exception when insufficient_privilege then null;end;
end $outsider$;
reset role;
delete from public.parent_links where parent_user_id='10000000-0000-0000-0000-000000000003';
set local role authenticated;
select set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000003',true);
do $revoked$ begin
 begin perform public.ranking_own_consent_v1('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','distance',null);raise exception 'Revoked parent allowed';exception when insufficient_privilege then null;end;
end $revoked$;
reset role;
insert into public.parent_links(team_id,athlete_id,parent_user_id) values
 ('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000003');
set local role authenticated;
select set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000004',true);
do $reattach$ begin
 if exists(select 1 from public.ranking_read_rows_v1('00000000-0000-0000-0000-000000000001','distance','2026-12-01','2026-12-31')) then raise exception 'Old parent consent restored after relink';end if;
end $reattach$;
reset role;
set local role anon;
select set_config('request.jwt.claim.sub','',true);
do $anonymous$ begin
 begin perform public.ranking_read_settings_v1('00000000-0000-0000-0000-000000000001');raise exception 'Anonymous ranking exposed';exception when insufficient_privilege then null;end;
end $anonymous$;
reset role;
