begin;
-- Synthetic roster and a legacy diary row with protected values.
insert into public.training_logs(id,team_id,athlete_id,log_date,detail,condition,fatigue,sleep_hours,weight_kg)
values('70000000-0000-0000-0000-000000000040','00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','2026-12-09','Synthetic historical diary',8,6,7.5,42);
insert into public.team_members values('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000003','parent') on conflict do nothing;
insert into public.parent_links values('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000003') on conflict do nothing;
insert into public.wellness_age_settings values('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','minor')
on conflict(team_id,athlete_id) do update set age_band='minor';
insert into public.wellness_staff values
('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000001'),
('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000006')
on conflict do nothing;
insert into public.staff_permissions_040(team_id,user_id,role,dashboard_read,feedback_read,feedback_create)
values('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000006','trainer',true,true,false)
on conflict(team_id,user_id) do update set dashboard_read=true,feedback_read=true,feedback_create=false;
create function pg_temp.protected_health() returns jsonb language sql as $$
 select public.read_health_040('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001',
 '2026-12-09','2026-12-09',array['diary_condition','diary_fatigue','diary_sleep','legacy_weight','injury'])
$$;

set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000006';
do $$
begin
 if jsonb_array_length(pg_temp.protected_health())<>0 then raise exception 'Assignment exposed unshared information'; end if;
 begin
  perform public.staff_dashboard_040('00000000-0000-0000-0000-000000000002','2026-12-11');
  raise exception 'Dashboard exposed another team';
 exception when insufficient_privilege then null;
 end;
 begin
  insert into public.staff_feedback_040(team_id,athlete_id,body) values('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','Read permission does not grant write');
  raise exception 'Read-only staff could post';
 exception when insufficient_privilege then null;
 end;
end $$;

set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000002';
do $$
begin
 if jsonb_array_length(pg_temp.protected_health())<>4 then raise exception 'Athlete lost original diary health values'; end if;
 perform public.save_training_session_039(
  '70000000-0000-0000-0000-000000000040','00000000-0000-0000-0000-000000000001',
  '20000000-0000-0000-0000-000000000001','2026-12-09','Synthetic historical diary edited',
  '{}','{"intensity":7,"distance_km":3}',null,null,null,null,true);
 if not exists(select 1 from jsonb_array_elements(pg_temp.protected_health()) v
  where v->>'field'='diary_condition' and (v->>'numeric_value')::numeric=8)
 then raise exception 'Editing a diary without a condition field changed the legacy condition'; end if;
 if not exists(select 1 from public.training_logs where id='70000000-0000-0000-0000-000000000040'
  and detail='Synthetic historical diary edited' and intensity=7 and distance_km=3)
 then raise exception 'Editing a legacy diary did not save the visible fields'; end if;
 begin
  perform condition from public.training_logs;
  raise exception 'Raw private column was readable';
 exception when insufficient_privilege then null;
 end;
 begin
  perform * from public.injury_entries;
  raise exception 'Raw injury rows were readable';
 exception when insufficient_privilege then null;
 end;
 perform public.save_morning_check_039('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001',
 '2026-12-09','{}','{"diary_condition":"guardian","diary_fatigue":"staff"}');
end $$;

set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$ begin
 if (select array_agg(v->>'field') from jsonb_array_elements(pg_temp.protected_health()) v) is distinct from array['diary_condition']
 then raise exception 'Guardian received an unshared item'; end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000006';
do $$ begin
 if (select array_agg(v->>'field') from jsonb_array_elements(pg_temp.protected_health()) v) is distinct from array['diary_fatigue']
 then raise exception 'Staff received an unshared item'; end if;
end $$;

set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
do $$ begin
 begin
  insert into public.injury_entries(team_id,athlete_id,kind,occurred_on,area,status)
  values('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','coach','2026-12-09','Forbidden','rehab');
  raise exception 'Coach wrote a health note without staff consent';
 exception when insufficient_privilege then null;
 end;
end $$;
insert into public.staff_feedback_040(team_id,athlete_id,log_id,body)
values('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','70000000-0000-0000-0000-000000000040','Synthetic advice');
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000002';
insert into public.feedback_receipts_040(message_id) select id from public.staff_feedback_040 where body='Synthetic advice';
insert into public.staff_feedback_040(team_id,athlete_id,log_id,body)
values('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','70000000-0000-0000-0000-000000000040','Synthetic reply');
do $$ begin
 if (select count(*) from public.health_access_history_040 where fields=array['diary_condition'] or fields=array['diary_fatigue'])<2
 then raise exception 'Disclosed fields were not audited'; end if;
end $$;
update public.wellness_preferences set scope='private' where field='diary_fatigue';
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000006';
do $$ begin
 if jsonb_array_length(pg_temp.protected_health())<>0 then raise exception 'Revoked value remains readable'; end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$ begin
 if exists(select 1 from public.staff_feedback_040) then raise exception 'Parent accessed a private thread'; end if;
end $$;
reset role;
do $$ begin
 if not exists(select 1 from public.feedback_receipts_040) or not exists(select 1 from public.notifications where title='指導メッセージが届きました' and user_id='10000000-0000-0000-0000-000000000002') then raise exception 'Read receipt or generic notice missing'; end if;
 if exists(select 1 from public.notifications where body like '%Synthetic advice%' or body like '%Synthetic reply%') then raise exception 'Notification leaked private content'; end if;
end $$;
rollback;
