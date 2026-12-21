-- Run only after the isolated fixture checks its initial role state.
begin;
do $$
begin
  if current_setting('sakura.fixture_parent_fees_v1',true) is distinct from 'enabled'
     or current_database() <> 'sakura_parent_fees_fixture'
     or coalesce(inet_server_addr() <> '127.0.0.1'::inet,false)
     or not exists(select from pg_catalog.pg_roles where rolname='fixture_gateway') then
    raise exception 'Disposable parent fees fixture required';
  end if;
end $$;
delete from public.parent_links
 where team_id='00000000-0000-0000-0000-000000000001'
   and athlete_id='20000000-0000-0000-0000-000000000001'
   and parent_user_id='10000000-0000-0000-0000-000000000003';
delete from public.team_members
 where team_id='00000000-0000-0000-0000-000000000001'
   and user_id='10000000-0000-0000-0000-000000000006'
   and role='coach';
commit;
