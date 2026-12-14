-- Disposable fixture only. Test SELECT through RLS and the predicates used for writes.
begin;
set local test.team='00000000-0000-0000-0000-000000000001';
set local test.room='91000000-0000-0000-0000-000000000001';
set local test.album='91000000-0000-0000-0000-000000000002';
set local test.group_room='91000000-0000-0000-0000-000000000003';
update public.teams set album_member_upload_enabled=true where id=current_setting('test.team')::uuid;
insert into public.chat_rooms(team_id,id,room_type) values
 (current_setting('test.team')::uuid,current_setting('test.room')::uuid,'team'),
 (current_setting('test.team')::uuid,current_setting('test.group_room')::uuid,'group');
insert into public.chat_room_members values(current_setting('test.team')::uuid,
 current_setting('test.group_room')::uuid,'10000000-0000-0000-0000-000000000002');
insert into public.team_albums values(current_setting('test.team')::uuid,
 current_setting('test.album')::uuid,current_setting('test.room')::uuid);
insert into public.album_media values(current_setting('test.team')::uuid,
 current_setting('test.album')::uuid,'fixture','10000000-0000-0000-0000-000000000002');
insert into storage.objects values('sakura-albums','fixture'),('other','fixture');

create function pg_temp.check_album(actor uuid,allowed boolean,can_remove boolean,group_access boolean)
returns void language plpgsql security invoker as $$
declare t uuid:=current_setting('test.team')::uuid;
begin
 perform set_config('request.jwt.claim.sub',actor::text,true);
 if public.can_access_chat(t,current_setting('test.room')::uuid) is distinct from allowed
    or public.can_access_chat(t,current_setting('test.group_room')::uuid) is distinct from group_access
    or public.can_upload_album_media(t,current_setting('test.album')::uuid) is distinct from allowed
    or public.can_delete_album_media('fixture') is distinct from can_remove
    or (select count(*) from public.team_albums)<>allowed::integer
    or (select count(*) from public.album_media)<>allowed::integer
    or (select count(*) from storage.objects)<>allowed::integer then
   raise exception 'Unexpected album or room access for fixture % (expected %)',actor,allowed;
 end if;
end $$;

set local role authenticated;
select pg_temp.check_album('10000000-0000-0000-0000-000000000001',true,true,false);
select pg_temp.check_album('10000000-0000-0000-0000-000000000002',true,true,true);
select pg_temp.check_album('10000000-0000-0000-0000-000000000003',true,false,false);
select pg_temp.check_album('10000000-0000-0000-0000-000000000005',false,false,false);
reset role;
update public.athletes set status='paused' where id='20000000-0000-0000-0000-000000000001';
set local role authenticated;
select pg_temp.check_album('10000000-0000-0000-0000-000000000002',false,false,false);
select pg_temp.check_album('10000000-0000-0000-0000-000000000003',false,false,false);
reset role;
insert into public.athletes(id,team_id,status,name) values
 ('91000000-0000-0000-0000-000000000004',current_setting('test.team')::uuid,'active','Fixture sibling');
insert into public.parent_links(team_id,athlete_id,parent_user_id) values
 (current_setting('test.team')::uuid,'91000000-0000-0000-0000-000000000004','10000000-0000-0000-0000-000000000003');
set local role authenticated;
select pg_temp.check_album('10000000-0000-0000-0000-000000000003',true,false,false);
reset role;
delete from public.parent_links where athlete_id='91000000-0000-0000-0000-000000000004';
update public.athletes set status='withdrawn' where id='20000000-0000-0000-0000-000000000001';
set local role authenticated;
select pg_temp.check_album('10000000-0000-0000-0000-000000000002',false,false,false);
select pg_temp.check_album('10000000-0000-0000-0000-000000000003',false,false,false);
reset role;
-- A second, independent coach role remains effective.
insert into public.team_members(team_id,user_id,role) values
 (current_setting('test.team')::uuid,'10000000-0000-0000-0000-000000000003','coach');
set local role authenticated;
select pg_temp.check_album('10000000-0000-0000-0000-000000000003',true,true,false);
reset role;
do $$begin
 if has_function_privilege('anon','public.can_access_chat(uuid,uuid)','EXECUTE')
    or has_table_privilege('anon','storage.objects','SELECT')
 then raise exception 'Unexpected anonymous room access'; end if;
end $$;
rollback;
