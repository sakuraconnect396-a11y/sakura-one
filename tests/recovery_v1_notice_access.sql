-- Run in the isolated legacy room fixture, with all writes rolled back.
begin;
set local test.team='00000000-0000-0000-0000-000000000001';
set local test.room='94000000-0000-0000-0000-000000000001';
set local test.message='94000000-0000-0000-0000-000000000002';
set local test.notice='94000000-0000-0000-0000-000000000003';
set local test.recipient='10000000-0000-0000-0000-000000000002';
insert into public.chat_rooms(team_id,id,room_type) values
 (current_setting('test.team')::uuid,current_setting('test.room')::uuid,'group');
insert into public.chat_room_members values(current_setting('test.team')::uuid,
 current_setting('test.room')::uuid,current_setting('test.recipient')::uuid);
insert into public.chat_messages values(current_setting('test.message')::uuid,
 current_setting('test.team')::uuid,current_setting('test.room')::uuid,null);
insert into public.notifications(id,team_id,user_id,notification_type,title,body,reference_id)
 values(current_setting('test.notice')::uuid,current_setting('test.team')::uuid,
 current_setting('test.recipient')::uuid,'chat','Fixture','Fixture',current_setting('test.message')::uuid);
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000002';
do $$begin
 if not exists(select from public.notifications where id=current_setting('test.notice')::uuid)
 then raise exception 'Member lost notification'; end if;
end $$;
reset role;
delete from public.chat_room_members where room_id=current_setting('test.room')::uuid;
set local role authenticated;
do $$begin
 if exists(select from public.notifications where id=current_setting('test.notice')::uuid)
 then raise exception 'Former group member saw notification'; end if;
 if public.mark_notification_read(current_setting('test.notice')::uuid)
 then raise exception 'Former group member marked notification read'; end if;
 perform public.mark_all_notifications_read(current_setting('test.team')::uuid);
end $$;
reset role;
do $$begin
 if not exists(select from public.notifications where id=current_setting('test.notice')::uuid and read_at is null)
 then raise exception 'Bulk read changed inaccessible row'; end if;
end $$;
insert into public.chat_room_members values(current_setting('test.team')::uuid,
 current_setting('test.room')::uuid,current_setting('test.recipient')::uuid);
update public.athletes set status='paused' where id='20000000-0000-0000-0000-000000000001';
insert into public.notifications(team_id,user_id,notification_type,title,body,reference_id)
 select team_id,user_id,notification_type,title,body,reference_id from public.notifications
 where id=current_setting('test.notice')::uuid;
do $$begin
 if (select count(*) from public.notifications where reference_id=current_setting('test.message')::uuid)<>1
 then raise exception 'Created a chat alert for a paused athlete'; end if;
end $$;
set local role authenticated;
do $$begin
 if exists(select from public.notifications where id=current_setting('test.notice')::uuid)
 then raise exception 'Paused member saw notification'; end if;
end $$;
reset role;
update public.athletes set status='active' where id='20000000-0000-0000-0000-000000000001';
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$begin
 if public.mark_notification_read(current_setting('test.notice')::uuid)
 then raise exception 'Other user marked notification read'; end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000002';
do $$begin
 if public.mark_notification_read(current_setting('test.notice')::uuid) is distinct from true
 then raise exception 'Restored access did not allow read'; end if;
 if public.mark_notification_read(current_setting('test.notice')::uuid) is distinct from false
 then raise exception 'Duplicate read changed row'; end if;
end $$;
reset role;
-- Exercise the real trigger order. The sender is not the recipient.
create function pg_temp.notify_fixture() returns trigger language plpgsql as $$
begin
 insert into public.notifications(team_id,user_id,notification_type,title,body,reference_id)
 select new.team_id,m.user_id,'chat','Fixture','Fixture',new.id from public.team_members m
 where m.team_id=new.team_id and m.user_id<>auth.uid();
 return new;
end $$;
create trigger notify_fixture after insert on public.chat_messages
 for each row execute function pg_temp.notify_fixture();
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
insert into public.chat_messages values('94000000-0000-0000-0000-000000000004',
 current_setting('test.team')::uuid,current_setting('test.room')::uuid,null);
do $$begin
 if (select count(*) from public.notifications where reference_id='94000000-0000-0000-0000-000000000004')<>1
    or not exists(select from public.notifications where reference_id='94000000-0000-0000-0000-000000000004'
                  and user_id=current_setting('test.recipient')::uuid)
 then raise exception 'Unexpected recipient set after chat insert'; end if;
end $$;
update public.chat_messages set deleted_at=now() where id='94000000-0000-0000-0000-000000000004';
insert into public.notifications(team_id,user_id,notification_type,title,body,reference_id)
 values(current_setting('test.team')::uuid,current_setting('test.recipient')::uuid,
 'system','Fixture','Fixture','94000000-0000-0000-0000-000000000005');
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000002';
do $$begin
 if exists(select from public.notifications where reference_id='94000000-0000-0000-0000-000000000004')
 then raise exception 'Deleted chat remained in notices'; end if;
 perform public.mark_all_notifications_read(current_setting('test.team')::uuid);
 if not exists(select from public.notifications where reference_id='94000000-0000-0000-0000-000000000005'
               and read_at is not null)
 then raise exception 'Valid system notification could not be marked read'; end if;
end $$;
rollback;
