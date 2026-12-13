-- Probes are rolled back and never run against a live database.
begin;
create function pg_temp.contact_poll(title_filter text) returns jsonb language sql as $$
 select item from jsonb_array_elements(public.team_poll_list_052('00000000-0000-0000-0000-000000000001')) item
 where item->>'title'=title_filter
$$;
create function pg_temp.contact_chat() returns jsonb language sql as $$
 select public.team_messages_list_052('00000000-0000-0000-0000-000000000001')
$$;
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
do $$
declare vote jsonb:=pg_temp.contact_poll('Recovery closed poll');
begin
 if (select count(*) from public.team_notes_052)<>2
  or not exists (select 1 from public.team_notes_052 where pinned and revision=2 and not archived and body='Synthetic fixture, updated')
  or not exists (select 1 from public.team_notes_052 where title='Recovery archived note' and archived and revision=2)
 then raise exception 'Restored coach notes missing revision, pin, or archived history'; end if;
 if vote->'totals' is distinct from '[2,2]'::jsonb or vote->'myChoices' is distinct from '[1]'::jsonb
    or (pg_temp.contact_poll('Recovery small poll')->'totals') is distinct from 'null'::jsonb
 then raise exception 'Restored coach poll aggregate, own response, or small response privacy changed'; end if;
 if jsonb_array_length(pg_temp.contact_chat())<>1
    or pg_temp.contact_chat()->0->>'body' is distinct from 'Synthetic restored chat'
    or pg_temp.contact_chat()->0->>'revision' is distinct from '2'
 then raise exception 'Restored chat version or archived visibility changed'; end if;
 if has_table_privilege(current_user,'private.team_ballots_052','SELECT')
    or has_table_privilege(current_user,'private.team_messages_052','SELECT')
 then raise exception 'Authenticated user can read restored private ballots'; end if;
 begin
   perform public.team_poll_vote_052('00000000-0000-0000-0000-000000000001',(vote->>'id')::uuid,array[2]);
   raise exception 'Restored closed poll accepted a vote';
 exception when invalid_parameter_value then null; end;
end$$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000002';
do $$
begin
 if (select count(*) from public.team_notes_052)<>1 or pg_temp.contact_poll('Recovery closed poll')->'myChoices' is distinct from '[2]'::jsonb
 then raise exception 'Restored athlete cannot see the active note and own vote only'; end if;
 update public.team_notes_052 set title='Unauthorized edit';
 if found then raise exception 'Athlete edited restored notes'; end if;
end$$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$
begin
 if (select count(*) from public.team_notes_052)<>1 or pg_temp.contact_poll('Recovery closed poll')->'myChoices' is distinct from '[1,2]'::jsonb
 then raise exception 'Restored parent access changed'; end if;
end$$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000005';
do $$
begin
 if exists(select 1 from public.team_notes_052) or pg_temp.contact_poll('Recovery closed poll') is not null or pg_temp.contact_chat() <> '[]'::jsonb
 then raise exception 'Restored contact data crossed team boundaries'; end if;
end$$;
reset role;
delete from public.parent_links where team_id='00000000-0000-0000-0000-000000000001' and parent_user_id='10000000-0000-0000-0000-000000000003';
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$
begin
 if exists(select 1 from public.team_notes_052) or pg_temp.contact_poll('Recovery closed poll') is not null or pg_temp.contact_chat() <> '[]'::jsonb
 then raise exception 'Restored contact access survived parent unlink'; end if;
end$$;
set local role anon;
do $$
begin
 if has_table_privilege(current_user,'public.team_notes_052','SELECT')
    or has_function_privilege(current_user,'public.team_poll_list_052(uuid,timestamptz,uuid)','EXECUTE')
 then raise exception 'Anonymous role can query restored contact data'; end if;
end$$;
rollback;
