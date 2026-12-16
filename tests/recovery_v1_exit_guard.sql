-- For a disposable restored catalog only. The existing rows are fictional.
-- Run after the exit preview and exit rehearsal drafts, never on an app DSN.
begin;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
set local role authenticated;
do $$
declare
 t constant uuid := '00000000-0000-0000-0000-000000000001';
 a constant uuid := '20000000-0000-0000-0000-000000000001';
 k text;
begin
 insert into public.athletes(team_id,name) values (t,'Fixture new registration');
 update public.athletes set status='paused' where id=a and team_id=t;
 if not found then raise exception 'Coach lost normal edit access'; end if;
 update public.athletes set status='active' where id=a and team_id=t;
 foreach k in array array['graduated','withdrawn'] loop
  begin
   update public.athletes set status=k where id=a and team_id=t;
   raise exception 'Direct terminal update accepted';
  exception when insufficient_privilege then
   if sqlerrm<>'Roster exit requires the reviewed workflow' then raise; end if;
  end;
  begin
   insert into public.athletes(team_id,name,status) values (t,'Fixture invalid registration',k);
   raise exception 'Direct terminal registration accepted';
  exception when insufficient_privilege then
   if sqlerrm<>'Roster exit requires the reviewed workflow' then raise; end if;
  end;
 end loop;
end $$;

reset role;
do $$
declare
 t constant uuid := '00000000-0000-0000-0000-000000000001';
 a constant uuid := '20000000-0000-0000-0000-000000000001';
 r constant uuid := '92000000-0000-0000-0000-000000000021';
 impact jsonb := private.former_athlete_exit_preview_v1(t,a,'graduated');
 result jsonb;
begin
 result := private.rehearse_former_athlete_exit_v1(t,a,'graduated',r,impact);
 if result->>'status' is distinct from 'graduated'
    or result->>'already_applied' is distinct from 'false'
    or (select status from public.athletes where id=a and team_id=t) is distinct from 'graduated'
    or exists(select from public.parent_links where athlete_id=a and team_id=t)
    or not exists(select from public.training_logs where athlete_id=a and team_id=t)
 then raise exception 'Reviewed exit did not protect links or history'; end if;
end $$;

set local role authenticated;
do $$
begin
 begin
  update public.athletes set status='active' where id='20000000-0000-0000-0000-000000000001';
  raise exception 'Direct reactivation accepted';
 exception when insufficient_privilege then
  if sqlerrm<>'Roster exit requires the reviewed workflow' then raise; end if;
 end;
end $$;
rollback;
