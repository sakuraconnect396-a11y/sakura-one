begin;
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
insert into public.staff_operations_045(team_id,kind,happened_on,subject,minutes,compensation_yen)
values('00000000-0000-0000-0000-000000000001','shift','2026-12-10','Fixture shift',90,2000);
update public.staff_operations_045 set voided=true where subject='Fixture shift';
do $$ begin
 if not exists(select 1 from public.staff_operations_045 where voided) then raise exception 'Shift cancellation lost';end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$ begin
 if exists(select 1 from public.staff_operations_045) then raise exception 'Guardian saw compensation';end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000005';
do $$ begin
 if exists(select 1 from public.staff_operations_045) then raise exception 'Other team saw compensation';end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
insert into public.training_team_settings(team_id,team_kind)
 values('00000000-0000-0000-0000-000000000001','middle_school')
 on conflict(team_id) do update set team_kind=excluded.team_kind;
insert into public.staff_operations_045(team_id,kind,happened_on,subject)
 values('00000000-0000-0000-0000-000000000001','handover','2026-12-10','Fixture handover');
do $$ begin
 if (select count(*) from public.staff_operations_045)<>1 then raise exception 'School saw club financial records';end if;
 insert into public.staff_operations_045(team_id,kind,happened_on,subject,minutes)
 values('00000000-0000-0000-0000-000000000001','shift','2026-12-10','Forbidden shift',20);
 raise exception 'School bypassed club-only shift restriction';
exception when insufficient_privilege then null;
end $$;
update public.training_team_settings set team_kind='company' where team_id='00000000-0000-0000-0000-000000000001';
do $$ begin
 if exists(select 1 from public.staff_operations_045) then raise exception 'Company saw club or school records';end if;
end $$;
rollback;
