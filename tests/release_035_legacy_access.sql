-- Exercise prior client access during the 0.35 DB-first deployment interval.
begin;
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
do $$
declare t uuid:='00000000-0000-0000-0000-000000000001';
 a uuid:='20000000-0000-0000-0000-000000000001'; code uuid;
begin
 if (select count(id) from public.athletes where team_id=t)<>1 then raise exception 'Legacy coach roster read failed';end if;
 code:=public.create_invite(t,a,'parent');
 if code is null or not public.revoke_invite(code) then raise exception 'Legacy invitation could not be created and revoked';end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$ begin
 if (select count(id) from public.training_logs where detail='架空の日誌')<>1
 then raise exception 'Linked parent cannot read the existing diary';end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000005';
do $$ begin
 if exists(select id from public.athletes) or exists(select id from public.training_logs)
 then raise exception 'Cross-team data visible';end if;
end $$;
rollback;
