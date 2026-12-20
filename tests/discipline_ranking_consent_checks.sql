-- Synthetic data only. All mutations isolated in this rolled-back test transaction.
begin;
create function public.rank_fixture_id(i int) returns uuid language sql immutable as $$
  select ('00000000-0000-0000-0000-'||lpad(i::text,12,'0'))::uuid
$$;
create function public.rank_fixture_month() returns date language sql stable as $$
  select date_trunc('month',statement_timestamp() at time zone 'Asia/Tokyo')::date
$$;
create function public.rank_fixture_act(i int) returns void language plpgsql as $$
begin perform pg_catalog.set_config('request.jwt.claim.sub',public.rank_fixture_id(i)::text,true); end
$$;
-- Use SET LOCAL ROLE for permission checks. The assertion helper is owner-only.
create function private.rank_fixture_expect(p_allowed boolean) returns void language plpgsql as $$
declare v_day date;
begin
  v_day := private.discipline_ranking_eligible_from_v1(public.rank_fixture_id(1),public.rank_fixture_id(10),public.rank_fixture_month());
  if (v_day is not null) is distinct from p_allowed then raise exception 'Expected eligibility %, got %',p_allowed,v_day; end if;
  if v_day is not null and v_day <> (statement_timestamp() at time zone 'Asia/Tokyo')::date+1 then
    raise exception 'Eligibility includes exercise before consent (%)',v_day;
  end if;
end $$;
create function public.rank_fixture_consent(p_role text,p_allow boolean default true,p_revision bigint default 1)
returns void language sql security invoker as $$
  select public.set_discipline_ranking_consent_v1(public.rank_fixture_id(1),public.rank_fixture_id(10),
    p_role,public.rank_fixture_month(),'middle_long','distance',p_revision,p_allow)
$$;
insert into public.teams values (public.rank_fixture_id(1)),(public.rank_fixture_id(2));
insert into public.athletes(team_id,id,user_id,status,event)
  values (public.rank_fixture_id(1),public.rank_fixture_id(10),public.rank_fixture_id(21),'active','中長距離'),
         (public.rank_fixture_id(1),public.rank_fixture_id(11),public.rank_fixture_id(25),'active','中長距離'),
         (public.rank_fixture_id(2),public.rank_fixture_id(12),public.rank_fixture_id(26),'active','中長距離');
insert into public.team_members values
  (public.rank_fixture_id(1),public.rank_fixture_id(20),'coach'),
  (public.rank_fixture_id(1),public.rank_fixture_id(21),'athlete'),
  (public.rank_fixture_id(1),public.rank_fixture_id(22),'parent'),
  (public.rank_fixture_id(1),public.rank_fixture_id(23),'parent'),
  (public.rank_fixture_id(1),public.rank_fixture_id(24),'parent'),
  (public.rank_fixture_id(1),public.rank_fixture_id(25),'athlete'),
  (public.rank_fixture_id(2),public.rank_fixture_id(26),'athlete');
insert into public.parent_links values
  (public.rank_fixture_id(1),public.rank_fixture_id(10),public.rank_fixture_id(22)),
  (public.rank_fixture_id(1),public.rank_fixture_id(10),public.rank_fixture_id(23)),
  (public.rank_fixture_id(1),public.rank_fixture_id(11),public.rank_fixture_id(24));
insert into public.training_ranking_preferences values
  (public.rank_fixture_id(1),public.rank_fixture_id(10),public.rank_fixture_id(21),'named');

set local role anon;
do $$begin
  begin perform public.rank_fixture_consent('athlete'); raise exception 'Anon allowed';
  exception when insufficient_privilege then null; end;
end $$;
reset role;

set local role authenticated;
select public.rank_fixture_act(20);
select * from public.save_discipline_ranking_settings_v1(public.rank_fixture_id(1),'middle_long','distance',true,true,0);
do $$begin
  for i in 20..26 loop
    perform public.rank_fixture_act(i);
    if i<>21 then
      begin perform public.rank_fixture_consent('athlete'); raise exception 'Non-subject athlete passed (%)',i;
      exception when insufficient_privilege then null; end;
    end if;
    if i not in (22,23) then
      begin perform public.rank_fixture_consent('parent'); raise exception 'Non-subject guardian passed (%)',i;
      exception when insufficient_privilege then null; end;
    end if;
  end loop;
  perform public.rank_fixture_act(22);
  begin perform * from public.get_own_discipline_ranking_board_v1(public.rank_fixture_id(1)); raise exception 'Parent can fetch board';
  exception when insufficient_privilege then null; end;
  begin perform * from private.discipline_ranking_consents_v1; raise exception 'Consent table readable';
  exception when insufficient_privilege then null; end;
  begin perform private.discipline_ranking_eligible_from_v1(public.rank_fixture_id(1),public.rank_fixture_id(10),public.rank_fixture_month());
    raise exception 'Eligibility helper callable';
  exception when insufficient_privilege then null; end;
end $$;
reset role;
select private.rank_fixture_expect(false); -- Old named is not a new approval.
set local role authenticated;
select public.rank_fixture_act(21);
do $$begin
  begin perform public.rank_fixture_consent('athlete',true,2); raise exception 'Stale revision accepted';
  exception when serialization_failure then null; end;
  begin perform public.set_discipline_ranking_consent_v1(public.rank_fixture_id(1),public.rank_fixture_id(10),
    'athlete',(public.rank_fixture_month()-interval '1 month')::date,'middle_long','distance',1,true);
    raise exception 'Past period accepted';
  exception when serialization_failure then null; end;
end $$;
select public.rank_fixture_consent('athlete');
select public.rank_fixture_consent('athlete'); -- Explicit retry is idempotent.
select public.rank_fixture_act(22);
select public.rank_fixture_consent('parent');
reset role;
select private.rank_fixture_expect(false);
set local role authenticated;
select public.rank_fixture_act(23);
select public.rank_fixture_consent('parent');
reset role;
select private.rank_fixture_expect(true);
savepoint full_consent;
update public.athletes set event='投てき' where id=public.rank_fixture_id(10);
update public.athletes set event='中長距離' where id=public.rank_fixture_id(10);
select private.rank_fixture_expect(false);
rollback to full_consent;
update public.athletes set status='paused' where id=public.rank_fixture_id(10);
update public.athletes set status='active' where id=public.rank_fixture_id(10);
select private.rank_fixture_expect(false);
rollback to full_consent;
insert into public.athletes(team_id,id,user_id,status,event)
  values (public.rank_fixture_id(1),public.rank_fixture_id(13),public.rank_fixture_id(21),'active','短距離');
delete from public.athletes where id=public.rank_fixture_id(13);
select private.rank_fixture_expect(false);
rollback to full_consent;
delete from public.parent_links where parent_user_id=public.rank_fixture_id(23);
select private.rank_fixture_expect(false); -- Losing a link must not make previously restricted results eligible.
insert into public.parent_links values (public.rank_fixture_id(1),public.rank_fixture_id(10),public.rank_fixture_id(23));
select private.rank_fixture_expect(false);
rollback to full_consent;
delete from public.team_members where user_id=public.rank_fixture_id(23) and role='parent';
insert into public.team_members values (public.rank_fixture_id(1),public.rank_fixture_id(23),'parent');
select private.rank_fixture_expect(false);
rollback to full_consent;
update public.training_ranking_preferences set visibility='anonymous' where user_id=public.rank_fixture_id(21);
select private.rank_fixture_expect(false);
set local role authenticated;
select public.rank_fixture_act(21);
do $$begin
  begin perform public.rank_fixture_consent('athlete'); raise exception 'Opt-out ignored';
  exception when insufficient_privilege then null; end;
end $$;
reset role;
update public.training_ranking_preferences set visibility='named' where user_id=public.rank_fixture_id(21);
select private.rank_fixture_expect(false);
rollback to full_consent;
set local role authenticated;
select public.rank_fixture_act(23);
select public.rank_fixture_consent('parent',false);
reset role;
select private.rank_fixture_expect(false);
rollback to full_consent;
set local role authenticated;
select public.rank_fixture_act(20);
select * from public.save_discipline_ranking_settings_v1(public.rank_fixture_id(1),'middle_long','distance',false,false,1);
select public.rank_fixture_act(23);
select public.rank_fixture_consent('parent',false); -- Withdrawal works even with coach visibility off.
select public.rank_fixture_act(20);
select * from public.save_discipline_ranking_settings_v1(public.rank_fixture_id(1),'middle_long','distance',true,true,2);
reset role;
select private.rank_fixture_expect(false);
rollback;
