-- Run only in the isolated room fixture. No push endpoint exists here.
begin;
do $$
declare
 t constant uuid:='00000000-0000-0000-0000-000000000001';
 u constant uuid:='10000000-0000-0000-0000-000000000002';
 a constant uuid:='20000000-0000-0000-0000-000000000001';
 room uuid:=gen_random_uuid(); msg uuid:=gen_random_uuid();
 sub uuid:=gen_random_uuid(); other_sub uuid:=gen_random_uuid();
 chat uuid:=gen_random_uuid(); normal uuid:=gen_random_uuid(); already_read uuid:=gen_random_uuid();
 muted uuid:=gen_random_uuid(); selected public.push_delivery_queue;
begin
 insert into public.chat_rooms(team_id,id,room_type) values(t,room,'group');
 insert into public.chat_room_members values(t,room,u);
 insert into public.chat_messages values(msg,t,room,null);
 insert into public.notifications(id,team_id,user_id,notification_type,title,body,reference_id)
 values(chat,t,u,'chat','Fixture','Fixture',msg),(normal,t,u,'system','Fixture','Fixture',null),
       (already_read,t,u,'system','Fixture','Fixture',null),(muted,t,u,'event','Fixture','Fixture',null);
 if not exists(select from public.notifications where id=chat) then raise exception 'Missing chat fixture'; end if;
 insert into public.push_subscriptions values(sub,u,true),(other_sub,gen_random_uuid(),true);
 insert into public.push_delivery_queue(notification_id,subscription_id)
 values(chat,sub),(normal,sub),(already_read,sub),(muted,sub),(normal,other_sub);
 update public.notifications set read_at=now() where id=already_read;
 insert into public.notification_settings values(t,u,'event',false);
 delete from public.chat_room_members where room_id=room;
 select * into strict selected from public.claim_push_deliveries(50);
 if selected.notification_id<>normal or selected.subscription_id<>sub or selected.status<>'processing'
    or selected.attempt_count<>1 or selected.processing_started_at is null
    or (select count(*) from public.push_delivery_queue where status='cancelled' and attempt_count=0)<>4
 then raise exception 'Claim did not isolate eligible recipient'; end if;
 if exists(select from public.claim_push_deliveries(50)) then raise exception 'Duplicate claim'; end if;
 insert into public.push_delivery_queue(notification_id,subscription_id,attempt_count,next_attempt_at)
 values(normal,sub,5,now()),(normal,sub,-1,now()),(normal,sub,null,now()),(normal,sub,0,null);
 if public.cancel_invalid_push_deliveries()<>4 then raise exception 'Malformed pending jobs not cancelled'; end if;
 insert into public.push_delivery_queue(notification_id,subscription_id,next_attempt_at) values(normal,sub,now()+interval '1 day');
 if exists(select from public.claim_push_deliveries(50)) then raise exception 'Future job claimed early'; end if;
 delete from public.push_delivery_queue where notification_id=normal and status='pending';
 insert into public.push_delivery_queue(notification_id,subscription_id,attempt_count)
 select normal,sub,-1 from generate_series(1,101);
 if exists(select from public.claim_push_deliveries(1)) then raise exception 'Invalid job claimed during bounded cleanup'; end if;
 if (select count(*) from public.push_delivery_queue where notification_id=normal and status='pending')<>1 then raise exception 'Claim cleanup exceeded batch'; end if;
 if public.cancel_invalid_push_deliveries()<>1 then raise exception 'Remaining invalid job not cancelled'; end if;


 if not public.recheck_push_delivery_v1(selected.id,1)
    or public.recheck_push_delivery_v1(selected.id,2)
    or public.recheck_push_delivery_v1(selected.id,null)
    or public.recheck_push_delivery_v1(null,1)
 then raise exception 'Invalid processing attempt fence'; end if;


 insert into public.chat_room_members values(t,room,u);
 insert into public.push_delivery_queue(notification_id,subscription_id) values(chat,sub);
 update public.chat_messages set deleted_at=now() where id=msg;
 if public.cancel_invalid_push_deliveries()<>1 then raise exception 'Deleted message pending'; end if;
 insert into public.push_delivery_queue(notification_id,subscription_id) values(normal,sub);
 update public.push_subscriptions set enabled=false where id=sub;
 if public.cancel_invalid_push_deliveries()<>1 then raise exception 'Disabled subscription pending'; end if;
 update public.push_subscriptions set enabled=true where id=sub;
 insert into public.push_delivery_queue(notification_id,subscription_id) values(normal,sub);
 update public.athletes set status='paused' where id=a;
 if public.cancel_invalid_push_deliveries()<>1 then raise exception 'Paused athlete pending'; end if;
 if (select status from public.push_delivery_queue where id=selected.id)<>'processing'
 then raise exception 'Changed an already claimed job'; end if;
 if public.recheck_push_delivery_v1(selected.id,2) then raise exception 'Stale attempt accepted'; end if;
 if (select status from public.push_delivery_queue where id=selected.id)<>'processing'
 then raise exception 'Stale attempt modified job'; end if;
 if public.recheck_push_delivery_v1(selected.id,1) then raise exception 'Revoked processing job accepted'; end if;
 if (select status from public.push_delivery_queue where id=selected.id)<>'cancelled'
    or (select processing_started_at from public.push_delivery_queue where id=selected.id) is not null
 then raise exception 'Revoked processing job not cancelled'; end if;
 if public.recheck_push_delivery_v1(selected.id,1) then raise exception 'Cancelled job accepted'; end if;
 update public.athletes set status='active' where id=a;
 update public.push_delivery_queue set status='processing',attempt_count=1,processing_started_at=now()  ,sent_at=now()-interval '1 day' where id=selected.id;

 if public.defer_unsent_push_v1(selected.id,1) is distinct from true then raise exception 'Unsent attempt not deferred'; end if;
 if exists(select from public.push_delivery_queue where id=selected.id and sent_at is not null) then raise exception 'Deferred job retained stale sent timestamp'; end if;
 if public.defer_unsent_push_v1(selected.id,1) is distinct from false then raise exception 'Duplicate defer accepted'; end if;
 if exists(select from public.claim_push_deliveries(50)) then raise exception 'Deferred job claimed early'; end if;
 update public.push_delivery_queue set next_attempt_at=now() ,sent_at=now()-interval '1 day' where id=selected.id;
 select * into strict selected from public.claim_push_deliveries(50);
 if selected.attempt_count<>2 then raise exception 'Deferred attempt fence failed'; end if;
 if selected.sent_at is not null then raise exception 'Claim retained stale sent timestamp'; end if;

 update public.push_delivery_queue set status='processing',attempt_count=2,processing_started_at=now()
 where id=selected.id;
 if public.recheck_push_delivery_v1(selected.id,1) then raise exception 'Old worker accepted after reclaim'; end if;
 if not public.recheck_push_delivery_v1(selected.id,2) then raise exception 'New worker rejected after reclaim'; end if;
 if public.authorize_push_send_once_v1(selected.id,1) is distinct from false then raise exception 'Stale ticket issued'; end if;
 if public.finish_push_delivery_v1(selected.id,2,true) is distinct from false then raise exception 'Success without ticket accepted'; end if;
 if public.authorize_push_send_once_v1(selected.id,2) is distinct from true then raise exception 'Ticket not issued'; end if;
 if public.authorize_push_send_once_v1(selected.id,2) is distinct from false then raise exception 'Duplicate ticket issued'; end if;
 if public.defer_unsent_push_v1(selected.id,2) is distinct from false then raise exception 'Authorized attempt deferred'; end if;
 if public.finish_push_delivery_v1(selected.id,1,true)
    or public.finish_push_delivery_v1(selected.id,2,null)
 then raise exception 'Invalid completion accepted'; end if;
 update public.push_delivery_queue set processing_started_at=now()-interval '30 minutes' where id=selected.id;
 if public.finish_push_delivery_v1(selected.id,2,true) is distinct from false then raise exception 'Expired success accepted'; end if;
 update public.push_delivery_queue set processing_started_at=now() where id=selected.id;
 if public.finish_push_delivery_v1(selected.id,2,true) is distinct from true then raise exception 'Completion failed'; end if;
 if public.finish_push_delivery_v1(selected.id,2,true) is distinct from false then raise exception 'Duplicate completion accepted'; end if;
 if not exists(select from public.push_delivery_queue where id=selected.id and status='sent' and sent_at is not null and processing_started_at is null)
 then raise exception 'Completion state incorrect'; end if;
 update public.push_delivery_queue set status='processing',attempt_count=3,processing_started_at=now(),sent_at=null where id=selected.id;
 if public.finish_push_delivery_v1(selected.id,3,false) is distinct from true then raise exception 'Cancellation failed'; end if;
 if public.finish_push_delivery_v1(selected.id,3,true) is distinct from false then raise exception 'Ambiguous send was not terminal'; end if;
 update public.push_delivery_queue set status='processing',attempt_count=4,processing_started_at=now() where id=selected.id;
 update public.notifications set read_at=now() where id=normal;
 if public.recheck_push_delivery_v1(selected.id,4) then raise exception 'Read notification accepted after reclaim'; end if;
 if (select status from public.push_delivery_queue where id=selected.id)<>'cancelled'
 then raise exception 'Read processing job not cancelled'; end if;

 update public.push_delivery_queue set status='processing',attempt_count=5,processing_started_at=now()-interval '31 minutes' where id=selected.id;
 if public.authorize_push_send_once_v1(selected.id,5) is distinct from false then raise exception 'Expired attempt authorized'; end if;
 update public.push_delivery_queue set status='processing',processing_started_at=null where id=selected.id;
 if public.quarantine_stale_push_v1()<>1 then raise exception 'Missing start time not quarantined'; end if;
 update public.push_delivery_queue set status='processing',processing_started_at=now()-interval '31 minutes' where id=selected.id;
 if public.quarantine_stale_push_v1()<>1 then raise exception 'Stale processing not quarantined'; end if;
 if public.finish_push_delivery_v1(selected.id,5,true) then raise exception 'Quarantined completion accepted'; end if;
 if exists(select from public.claim_push_deliveries(50)) then raise exception 'Quarantined job reclaimed'; end if;
 update public.push_delivery_queue set status='processing',processing_started_at=now() where id=selected.id;
 if public.quarantine_stale_push_v1()<>0 then raise exception 'Fresh processing quarantined'; end if;
 update public.push_delivery_queue set processing_started_at=now()+interval '1 minute' where id=selected.id;
 update public.push_delivery_queue set attempt_count=4 where id=selected.id;
 if public.defer_unsent_push_v1(selected.id,4) then raise exception 'Future processing deferred'; end if;
 if public.finish_push_delivery_v1(selected.id,4,true) then raise exception 'Future success accepted'; end if;
 update public.push_delivery_queue set attempt_count=5 where id=selected.id;
 if not exists(select from public.push_queue_health_v1() where stale=1) then raise exception 'Future processing not diagnosed'; end if;
 if public.quarantine_stale_push_v1()<>1 then raise exception 'Future processing not quarantined'; end if;
 update public.push_delivery_queue set status='processing',processing_started_at=now() where id=selected.id;

 if not exists(select from public.push_queue_health_v1() where pending=0 and due=0 and processing=1 and stale=0 and cancelled>=4) then raise exception 'Queue health counts incorrect'; end if;
 if not public.finish_push_delivery_v1(selected.id,5,false) then raise exception 'Fixture cleanup failed'; end if;
 insert into public.push_delivery_queue(notification_id,subscription_id,status,processing_started_at)
 values(normal,sub,'pending',null),(normal,sub,'pending',null),
 (normal,sub,'processing',now()-interval '31 minutes'),(normal,sub,'processing',null);
 if not exists(select from public.maintain_push_queue_v1(1) where invalid_cancelled=1 and stale_cancelled=1) then raise exception 'Maintenance batch limit failed'; end if;
 if not exists(select from public.maintain_push_queue_v1(1) where invalid_cancelled=1 and stale_cancelled=1) then raise exception 'Maintenance remainder failed'; end if;
 if not exists(select from public.maintain_push_queue_v1(1) where invalid_cancelled=0 and stale_cancelled=0) then raise exception 'Maintenance not idempotent'; end if;
 -- Retention is owner-only and never removes recent or uncertain deliveries.
 insert into public.push_delivery_queue(notification_id,subscription_id,status,sent_at)
 values(normal,sub,'sent',now()-interval '91 days'),(normal,sub,'sent',now()-interval '92 days'),
 (normal,sub,'sent',now()),(normal,sub,'cancelled',now()-interval '100 days');
 if not exists(select from public.preview_sent_push_retention_v1() where eligible=2 and oldest_sent_at=now()-interval '92 days') then raise exception 'Retention preview incorrect'; end if;
 if public.prune_sent_push_v1(1)<>1 or public.prune_sent_push_v1(1)<>1 or public.prune_sent_push_v1(1)<>0 then raise exception 'Retention batch failed'; end if;
 if not exists(select from public.preview_sent_push_retention_v1() where eligible=0 and oldest_sent_at is null) then raise exception 'Retention preview after cleanup incorrect'; end if;
 if not exists(select from public.push_delivery_queue where notification_id=normal and status='sent' and sent_at=now()) then raise exception 'Recent delivery pruned'; end if;
 if not exists(select from public.push_delivery_queue where notification_id=normal and status='cancelled' and sent_at=now()-interval '100 days') then raise exception 'Uncertain delivery pruned'; end if;




end $$;
set local role service_role;
do $$begin
 if has_function_privilege(current_user,'public.preview_sent_push_retention_v1()','EXECUTE') or has_function_privilege(current_user,'public.prune_sent_push_v1(integer)','EXECUTE') then raise exception 'Worker retention exposed'; end if;
 if not has_function_privilege(current_user,'public.push_queue_health_v1()','EXECUTE') or not exists(select from public.push_queue_health_v1()) then raise exception 'Worker health unavailable'; end if;
 if has_function_privilege(current_user,'public.finish_push_delivery(uuid,boolean)','EXECUTE')
    or has_function_privilege(current_user,'public.recover_push_deliveries()','EXECUTE') then raise exception 'Legacy worker RPC still executable'; end if;
 if not has_function_privilege(current_user,'public.authorize_push_send_once_v1(uuid,integer)','EXECUTE') or public.authorize_push_send_once_v1(null,1) is distinct from false then raise exception 'Unexpected worker ticket access'; end if;

 if not has_function_privilege(current_user,'public.recheck_push_delivery_v1(uuid,integer)','EXECUTE') or public.recheck_push_delivery_v1(null,1) then raise exception 'Unexpected worker recheck access'; end if;
 if exists(select from public.claim_push_deliveries(1)) then raise exception 'Unexpected worker claim'; end if;
end $$;
reset role;
do $$begin
 if not exists(select from pg_catalog.pg_class where oid='private.push_send_ticket_v1'::regclass and relrowsecurity) then raise exception 'Ticket RLS disabled'; end if;
 if not exists(select from pg_catalog.pg_constraint where conrelid='private.push_send_ticket_v1'::regclass and contype='p') then raise exception 'Ticket uniqueness missing'; end if;
 if not exists(select from pg_catalog.pg_constraint where conrelid='private.push_send_ticket_v1'::regclass and contype='f' and confdeltype='c') then raise exception 'Ticket cascade missing'; end if;
end $$;
-- Validate the full worker RPC contract, not just selected functions.
do $$declare fn text;
begin
 foreach fn in array array['public.claim_push_deliveries(integer)','public.cancel_invalid_push_deliveries()','public.recheck_push_delivery_v1(uuid,integer)','public.authorize_push_send_once_v1(uuid,integer)','public.finish_push_delivery_v1(uuid,integer,boolean)','public.quarantine_stale_push_v1()','public.maintain_push_queue_v1(integer)','public.defer_unsent_push_v1(uuid,integer)','public.push_queue_health_v1()'] loop
 if not has_function_privilege('service_role',fn,'EXECUTE') then raise exception 'Worker RPC unavailable: %',fn; end if;
 end loop;
end $$;
-- Resolve private object names as the fixture owner, not the restricted worker.
do $$begin
 if has_table_privilege('service_role','private.push_send_ticket_v1','INSERT')
    or has_table_privilege('service_role','private.push_send_ticket_v1','UPDATE')
    or has_table_privilege('service_role','private.push_send_ticket_v1','DELETE')
 then raise exception 'Worker can forge or remove ticket'; end if;
end $$;
do $$declare actor text;
begin
 foreach actor in array array['anon','authenticated'] loop
  if has_function_privilege(actor,'public.claim_push_deliveries(integer)','EXECUTE')
    or has_function_privilege(actor,'public.cancel_invalid_push_deliveries()','EXECUTE')
    or has_function_privilege(actor,'public.recheck_push_delivery_v1(uuid,integer)','EXECUTE')
    or has_function_privilege(actor,'public.finish_push_delivery_v1(uuid,integer,boolean)','EXECUTE')
    or has_function_privilege(actor,'public.quarantine_stale_push_v1()','EXECUTE')
    or has_function_privilege(actor,'public.push_queue_health_v1()','EXECUTE')
    or has_function_privilege(actor,'public.maintain_push_queue_v1(integer)','EXECUTE')
    or has_function_privilege(actor,'public.defer_unsent_push_v1(uuid,integer)','EXECUTE')
    or has_function_privilege(actor,'public.prune_sent_push_v1(integer)','EXECUTE')
    or has_function_privilege(actor,'public.preview_sent_push_retention_v1()','EXECUTE')
    or has_function_privilege(actor,'public.authorize_push_send_once_v1(uuid,integer)','EXECUTE')
    or has_function_privilege(actor,'private.push_eligible_v1(uuid,uuid)','EXECUTE')
  then raise exception 'Queue functions exposed to %',actor; end if;
 end loop;
end $$;
rollback;
