begin;
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
insert into public.club_inventory_044(team_id,kind,name,variant)
values ('00000000-0000-0000-0000-000000000001','wear','Fixture shirt','M');
do $$
declare t uuid:='00000000-0000-0000-0000-000000000001'; i uuid;
        o uuid:='b8000000-0000-0000-0000-000000000001';
begin
 select id into i from public.club_inventory_044 where team_id=t;
 if public.record_club_inventory_044(t,i,o,5,'receipt')<>5 then raise exception 'Receipt not reflected';end if;
 if public.record_club_inventory_044(t,i,o,5,'receipt')<>5 then raise exception 'Replay changed stock';end if;
 if (select count(*) from public.club_inventory_movements_044)<>1 then raise exception 'Replay created another movement';end if;
 begin
  perform public.record_club_inventory_044(t,i,gen_random_uuid(),-6,'sale');
  raise exception 'Negative stock was accepted';
 exception when invalid_parameter_value then null;
 end;
 if public.record_club_inventory_044(t,i,gen_random_uuid(),-2,'sale')<>3 then raise exception 'Sale not reflected';end if;
 perform set_config('test.inventory',i::text,true);
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000005';
do $$ begin
 if exists(select 1 from public.club_inventory_044) or exists(select 1 from public.club_inventory_movements_044) then
  raise exception 'Cross-team inventory leak';end if;
 perform public.record_club_inventory_044('00000000-0000-0000-0000-000000000001',current_setting('test.inventory')::uuid,gen_random_uuid(),1,'receipt');
 raise exception 'Cross-team update succeeded';
exception when insufficient_privilege then null;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$ begin
 if exists(select 1 from public.club_inventory_044) then raise exception 'Guardian inventory leak';end if;
end $$;
rollback;
