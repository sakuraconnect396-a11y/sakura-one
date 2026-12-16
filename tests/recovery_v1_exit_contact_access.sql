-- Compose the former-athlete drafts with the isolated legacy room, note and
-- notification candidates. No real storage objects, subscribers or delivery.
begin;
set local test.old_club='00000000-0000-0000-0000-000000000001';
set local test.other_club='00000000-0000-0000-0000-000000000002';
set local test.coach='10000000-0000-0000-0000-000000000001';
set local test.athlete='10000000-0000-0000-0000-000000000002';
set local test.guardian='10000000-0000-0000-0000-000000000003';
set local test.unrelated='10000000-0000-0000-0000-000000000005';

create function pg_temp.exit_fixture_athlete(a uuid, new_status text) returns void
language plpgsql security invoker as $$
declare t uuid:=current_setting('test.old_club')::uuid;
begin
 perform set_config('request.jwt.claim.sub',current_setting('test.coach'),true);
 perform private.rehearse_former_athlete_exit_v1(t,a,new_status,gen_random_uuid(),
   private.former_athlete_exit_review_v1(t,a,new_status));
end $$;

do $$
declare
 t uuid:=current_setting('test.old_club')::uuid; b uuid:=current_setting('test.other_club')::uuid;
 coach uuid:=current_setting('test.coach')::uuid; u uuid:=current_setting('test.athlete')::uuid;
 guardian uuid:=current_setting('test.guardian')::uuid;
 sibling uuid:='92000000-0000-0000-0000-000000000001';
 other_child uuid:='92000000-0000-0000-0000-000000000002';
 room uuid:='92000000-0000-0000-0000-000000000010';
 group_room uuid:='92000000-0000-0000-0000-000000000011';
 message uuid:='92000000-0000-0000-0000-000000000012';
 restricted_message uuid:='92000000-0000-0000-0000-000000000013';
 sid_a uuid:=gen_random_uuid(); sid_g uuid:=gen_random_uuid();
begin
 insert into public.team_members(team_id,user_id,role) values(b,guardian,'parent');
 insert into public.athletes(id,team_id,name,status) values
 (sibling,t,'Synthetic sibling','active'),(other_child,b,'Synthetic other child','active');
 insert into public.parent_links(team_id,athlete_id,parent_user_id) values
 (t,sibling,guardian),(b,other_child,guardian);
 insert into public.chat_rooms(team_id,id,room_type) values(t,room,'team'),(t,group_room,'group');
 insert into public.chat_room_members values(t,group_room,u);
 insert into public.chat_messages values(message,t,room,null),(restricted_message,t,group_room,null);
 insert into public.team_albums values(t,room,room),(t,group_room,group_room);
 insert into public.album_media values(t,room,'exit-team-fixture',coach),(t,group_room,'exit-group-fixture',u);
 insert into storage.objects values('sakura-albums','exit-team-fixture'),('sakura-albums','exit-group-fixture');
 perform set_config('request.jwt.claim.sub',coach::text,true);
 insert into public.team_notes_052(team_id,title,body) values(t,'Exit contact fixture','Synthetic note');
 insert into public.notifications(id,team_id,user_id,notification_type,title,body,reference_id)
 values('92000000-0000-0000-0000-000000000021',t,u,'chat','Synthetic athlete team chat','Fixture',message),
 ('92000000-0000-0000-0000-000000000022',t,u,'chat','Synthetic athlete room chat','Fixture',restricted_message),
 ('92000000-0000-0000-0000-000000000023',t,guardian,'chat','Synthetic guardian chat','Fixture',message),
 ('92000000-0000-0000-0000-000000000024',b,guardian,'system','Synthetic other team notice','Fixture',null),
 ('92000000-0000-0000-0000-000000000025',t,coach,'chat','Synthetic coach chat','Fixture',message);
 insert into public.push_subscriptions values(sid_a,u,true),(sid_g,guardian,true);
 -- In-flight deliveries prior to the status update. Authorize via the worker gate
 -- after each status change, not via the test stub or an external recipient.
 insert into public.push_delivery_queue(id,notification_id,subscription_id,status,attempt_count,processing_started_at)
 values('92000000-0000-0000-0000-000000000031','92000000-0000-0000-0000-000000000022',sid_a,'processing',1,now()),
 ('92000000-0000-0000-0000-000000000032','92000000-0000-0000-0000-000000000023',sid_g,'processing',1,now()),
 ('92000000-0000-0000-0000-000000000033','92000000-0000-0000-0000-000000000024',sid_g,'processing',1,now());
end $$;

create function pg_temp.check_exit_contact(actor text,note_allowed boolean,team_allowed boolean,group_allowed boolean,notices integer,other_notices integer)
returns void language plpgsql security invoker as $$
declare t uuid:=current_setting('test.old_club')::uuid;
begin
 perform set_config('request.jwt.claim.sub',actor,true);
 if public.can_access_chat(t,'92000000-0000-0000-0000-000000000010') is distinct from team_allowed
    or public.can_access_chat(t,'92000000-0000-0000-0000-000000000011') is distinct from group_allowed
    or exists(select from public.team_notes_052 where team_id=t and title='Exit contact fixture') is distinct from note_allowed
    or (select count(*) from public.team_albums where team_id=t)<>team_allowed::int+group_allowed::int
    or (select count(*) from public.album_media where team_id=t)<>team_allowed::int+group_allowed::int
    or (select count(*) from storage.objects where name like 'exit-%-fixture')<>team_allowed::int+group_allowed::int
    or (select count(*) from public.notifications where team_id=t and id::text like '92000000-%')<>notices
    or (select count(*) from public.notifications where team_id=current_setting('test.other_club')::uuid
        and id='92000000-0000-0000-0000-000000000024')<>other_notices then
  raise exception 'Unexpected fixture contact access (actor %)',actor;
 end if;
end $$;

set local role authenticated;
select pg_temp.check_exit_contact(current_setting('test.athlete'),true,true,true,2,0);
select pg_temp.check_exit_contact(current_setting('test.guardian'),true,true,false,1,1);
select pg_temp.check_exit_contact(current_setting('test.unrelated'),false,false,false,0,0);
reset role;

select pg_temp.exit_fixture_athlete('20000000-0000-0000-0000-000000000001','graduated');

set local role authenticated;
select pg_temp.check_exit_contact(current_setting('test.athlete'),false,false,false,0,0);
select pg_temp.check_exit_contact(current_setting('test.guardian'),true,true,false,1,1);
select pg_temp.check_exit_contact(current_setting('test.coach'),true,true,false,1,0);
do $$begin
 perform set_config('request.jwt.claim.sub',current_setting('test.athlete'),true);
 if public.mark_notification_read('92000000-0000-0000-0000-000000000022') is distinct from false
 then raise exception 'Graduate changed a hidden notice'; end if;
end $$;
reset role;

set local role service_role;
do $$begin
 if public.authorize_push_send_once_v1('92000000-0000-0000-0000-000000000031',1) is distinct from false
    or public.recheck_push_delivery_v1('92000000-0000-0000-0000-000000000032',1) is distinct from true
 then raise exception 'Wrong in-flight decision after graduation'; end if;
end $$;
reset role;

-- A paused sibling still counts as enrolled for team-wide access, not as an
-- active recipient of notes, room messages, albums or delivery.
update public.athletes set status='paused' where id='92000000-0000-0000-0000-000000000001';
set local role authenticated;
select pg_temp.check_exit_contact(current_setting('test.guardian'),false,false,false,0,1);
do $$begin
 if not public.is_team_member(current_setting('test.old_club')::uuid)
    or public.mark_all_notifications_read(current_setting('test.old_club')::uuid)<>0
 then raise exception 'Paused sibling contact scope mismatch'; end if;
end $$;
reset role;

select pg_temp.exit_fixture_athlete('92000000-0000-0000-0000-000000000001','withdrawn');
set local role authenticated;
select pg_temp.check_exit_contact(current_setting('test.guardian'),false,false,false,0,1);
do $$begin
 if public.is_team_member(current_setting('test.old_club')::uuid)
    or not public.is_team_member(current_setting('test.other_club')::uuid)
 then raise exception 'Sibling withdrawal changed the wrong membership'; end if;
end $$;
reset role;

set local role service_role;
do $$begin
 if public.authorize_push_send_once_v1('92000000-0000-0000-0000-000000000032',1) is distinct from false
    or public.authorize_push_send_once_v1('92000000-0000-0000-0000-000000000033',1) is distinct from true
 then raise exception 'Wrong in-flight decision after final sibling withdrawal'; end if;
end $$;
reset role;
do $$begin
 if (select count(*) from public.push_delivery_queue where id::text like '92000000-%' and status='cancelled')<>2
    or (select count(*) from public.notifications where id::text like '92000000-%' and read_at is null)<>5
    or not exists(select from public.chat_room_members where user_id=current_setting('test.athlete')::uuid)
    or not exists(select from public.team_notes_052 where title='Exit contact fixture')
    or (select count(*) from storage.objects where name like 'exit-%-fixture')<>2
 then raise exception 'Exit deleted history or failed to cancel a delivery'; end if;
 if has_function_privilege('anon','public.can_access_chat(uuid,uuid)','EXECUTE')
    or has_table_privilege('anon','public.team_notes_052','SELECT')
    or has_table_privilege('anon','storage.objects','SELECT')
    or has_table_privilege('anon','public.notifications','SELECT')
    or has_function_privilege('authenticated','public.authorize_push_send_once_v1(uuid,integer)','EXECUTE')
 then raise exception 'Anonymous or client-only access unexpectedly widened'; end if;
end $$;
rollback;
