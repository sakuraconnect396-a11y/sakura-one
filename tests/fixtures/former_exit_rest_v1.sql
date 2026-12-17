-- Disposable Auth/REST integration test only. Not a migration or an app API.
begin;
do $$
begin
 if current_setting('sakura.fixture_exit_rest_v1',true) is distinct from 'enabled'
    or inet_server_addr() is not null
    or not exists(select from pg_catalog.pg_roles where rolname='fixture_gateway')
 then raise exception 'Disposable local fixture required'; end if;
end $$;

insert into public.teams(id,name)
values('00000000-0000-0000-0000-000000000098','Synthetic Exit REST');
insert into public.team_members(team_id,user_id,role) values
 ('00000000-0000-0000-0000-000000000098','10000000-0000-0000-0000-000000000001','coach'),
 ('00000000-0000-0000-0000-000000000098','10000000-0000-0000-0000-000000000005','coach'),
 ('00000000-0000-0000-0000-000000000098','10000000-0000-0000-0000-000000000002','athlete'),
 ('00000000-0000-0000-0000-000000000098','10000000-0000-0000-0000-000000000003','parent');
insert into private.grow_up_graduation_source_v1(team_id,representative_id)
values('00000000-0000-0000-0000-000000000098','10000000-0000-0000-0000-000000000001');
insert into public.athletes(id,team_id,name,status,user_id) values
 ('20000000-0000-0000-0000-000000000098','00000000-0000-0000-0000-000000000098',
  'Synthetic Exit Athlete','active','10000000-0000-0000-0000-000000000002'),
 ('20000000-0000-0000-0000-000000000099','00000000-0000-0000-0000-000000000098',
  'Synthetic Exit Sibling','paused',null);
insert into public.parent_links(team_id,athlete_id,parent_user_id)
select a.team_id,a.id,'10000000-0000-0000-0000-000000000003'
from public.athletes a where a.team_id='00000000-0000-0000-0000-000000000098';
insert into public.training_logs(team_id,athlete_id,log_date,detail,distance_km)
values('00000000-0000-0000-0000-000000000098','20000000-0000-0000-0000-000000000098',
       '2026-12-08','Synthetic Exit REST Diary',4.25);
insert into public.team_invites(team_id,athlete_id,role,created_by,expires_at)
values('00000000-0000-0000-0000-000000000098','20000000-0000-0000-0000-000000000098',
       'parent','10000000-0000-0000-0000-000000000001',clock_timestamp()+interval '1 day');

-- PostgREST sees test functions only in the isolated fixture schema catalog.
-- Hard binding cannot be widened by a caller's team, athlete, or input JSON.
create function public.fixture_prepare_exit_v1(p_team uuid,p_athlete uuid,p_status text)
returns jsonb language plpgsql security definer set search_path='' as $$
begin
 if p_team is distinct from '00000000-0000-0000-0000-000000000098'::uuid
   or p_athlete is distinct from '20000000-0000-0000-0000-000000000098'::uuid
 then raise exception 'Fixture target unavailable' using errcode='42501'; end if;
 return private.prepare_former_athlete_exit_ticket_v1(p_team,p_athlete,p_status);
end $$;
create function public.fixture_confirm_exit_v1(p_ticket uuid)
returns jsonb language plpgsql security definer set search_path='' as $$
begin
 if auth.uid() is null or not exists(
   select from private.former_athlete_exit_tickets_v1 t where t.ticket_id=p_ticket
   and t.actor_id=auth.uid()
   and t.team_id='00000000-0000-0000-0000-000000000098'
   and t.athlete_id='20000000-0000-0000-0000-000000000098'
 ) then raise exception 'Fixture target unavailable' using errcode='42501'; end if;
 return private.confirm_former_athlete_exit_ticket_v1(p_ticket);
end $$;
revoke all on function public.fixture_prepare_exit_v1(uuid,uuid,text),
 public.fixture_confirm_exit_v1(uuid) from public,anon,authenticated;
grant execute on function public.fixture_prepare_exit_v1(uuid,uuid,text),
 public.fixture_confirm_exit_v1(uuid) to authenticated;
commit;
