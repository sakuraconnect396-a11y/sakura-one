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
 i1 constant uuid := '82000000-0000-0000-0000-000000000021';
 i2 constant uuid := '82000000-0000-0000-0000-000000000022';
 review jsonb;
 changed_review jsonb;
 result jsonb;
begin
 if has_function_privilege('anon','private.former_athlete_exit_review_v1(uuid,uuid,text)','execute')
    or has_function_privilege('authenticated','private.former_athlete_exit_review_v1(uuid,uuid,text)','execute') then
  raise exception 'Private review permission was exposed';
 end if;
 insert into public.team_invites(id,team_id,athlete_id,role,created_by,expires_at)
 values(i1,t,a,'parent',auth.uid(),statement_timestamp()+interval '1 hour');
 review := private.former_athlete_exit_review_v1(t,a,'graduated');
 update public.team_invites set revoked_at=statement_timestamp() where id=i1;
 insert into public.team_invites(id,team_id,athlete_id,role,created_by,expires_at)
 values(i2,t,a,'parent',auth.uid(),statement_timestamp()+interval '1 hour');
 changed_review := private.former_athlete_exit_review_v1(t,a,'graduated');
 if changed_review->'impact' is distinct from review->'impact'
    or changed_review->>'fingerprint' is not distinct from review->>'fingerprint' then
  raise exception 'Equal counts did not distinguish new invite';
 end if;
 begin
  perform private.rehearse_former_athlete_exit_v1(t,a,'graduated',r,review);
  raise exception 'Unreviewed invite accepted';
 exception when serialization_failure then
  if sqlerrm<>'Exit impact changed; review again' then raise; end if;
 end;
 if exists(select from private.former_athlete_exit_receipts_v1 where request_id=r)
    or not exists(select from public.team_invites where id=i2 and revoked_at is null)
    or not exists(select from public.parent_links where athlete_id=a and team_id=t) then
  raise exception 'Rejected exit wrote state';
 end if;
 result := private.rehearse_former_athlete_exit_v1(t,a,'graduated',r,changed_review);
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
