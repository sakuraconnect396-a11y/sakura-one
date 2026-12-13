-- Only synthetic data, written through the same roles as the app.
begin;
select set_config('test.contact_team','00000000-0000-0000-0000-000000000001',true);
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
insert into public.team_notes_052(team_id,title,body,pinned) values
 (current_setting('test.contact_team')::uuid,'Recovery active note','Synthetic fixture, original',true),
 (current_setting('test.contact_team')::uuid,'Recovery archived note','Synthetic fixture, withdrawn',false);
update public.team_notes_052 set body='Synthetic fixture, updated' where title='Recovery active note';
update public.team_notes_052 set archived=true where title='Recovery archived note';
select set_config('test.contact_poll',
 public.team_poll_create_052(current_setting('test.contact_team')::uuid,'Recovery closed poll',array['Synthetic A','Synthetic B'],true,now()+interval '2 days')::text,true);
select set_config('test.small_poll',
 public.team_poll_create_052(current_setting('test.contact_team')::uuid,'Recovery small poll',array['Synthetic C','Synthetic D'],false,now()+interval '2 days')::text,true);
select public.team_poll_vote_052(current_setting('test.contact_team')::uuid,current_setting('test.contact_poll')::uuid,array[1]);
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000002';
select public.team_poll_vote_052(current_setting('test.contact_team')::uuid,current_setting('test.contact_poll')::uuid,array[2]);
select public.team_poll_vote_052(current_setting('test.contact_team')::uuid,current_setting('test.small_poll')::uuid,array[1]);
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
select public.team_poll_vote_052(current_setting('test.contact_team')::uuid,current_setting('test.contact_poll')::uuid,array[1,2]);
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
select public.team_poll_close_052(current_setting('test.contact_team')::uuid,current_setting('test.contact_poll')::uuid);
select public.team_poll_close_052(current_setting('test.contact_team')::uuid,current_setting('test.small_poll')::uuid);
do $$
declare team uuid:=current_setting('test.contact_team')::uuid;
begin
 if not public.team_messages_write_052(team,'81000000-0000-0000-0000-000000000001','send','Synthetic pre-edit chat','Fixture')
 then raise exception 'Could not seed active chat'; end if;
 if not public.team_messages_write_052(team,'81000000-0000-0000-0000-000000000001','edit','Synthetic restored chat',null,1)
 then raise exception 'Could not edit active chat'; end if;
 if not public.team_messages_write_052(team,'81000000-0000-0000-0000-000000000002','send','Synthetic hidden chat','Fixture')
 then raise exception 'Could not seed hidden chat'; end if;
 if not public.team_messages_write_052(team,'81000000-0000-0000-0000-000000000002','archive',null,null,1)
 then raise exception 'Could not archive hidden chat'; end if;
end$$;
commit;
