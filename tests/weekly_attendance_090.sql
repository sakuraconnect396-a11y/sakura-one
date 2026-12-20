begin;
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000002';
do $$
declare t uuid:='00000000-0000-0000-0000-000000000001'; a uuid:='20000000-0000-0000-0000-000000000001';
begin
 begin
  insert into practice_week_090(team_id,athlete_id,course,days) values(t,a,'weekly',3);
  raise exception 'weekly multiple accepted';
 exception when check_violation then null; end;
 begin
  insert into practice_week_090(team_id,athlete_id,course,days) values(t,a,'free',0);
  raise exception 'empty schedule accepted';
 exception when check_violation then null; end;
 insert into practice_week_090(team_id,athlete_id,course,days) values(t,a,'free',127);
 insert into practice_absence_090(team_id,athlete_id,practice_date,reason) values(t,a,current_date+7,'fixture');
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000005';
do $$begin
 if exists(select from practice_week_090) or exists(select from practice_absence_090) then raise exception 'unrelated parent read';end if;
 delete from practice_absence_090;
 if found then raise exception 'unrelated parent write';end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000004';
do $$begin if exists(select from practice_absence_090) then raise exception 'other team read';end if;end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
do $$begin if not exists(select from practice_absence_090) then raise exception 'coach missing notice';end if;end $$;
rollback;
