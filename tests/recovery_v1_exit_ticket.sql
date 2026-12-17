-- Disposable, synthetic fixtures; every test write rolls back.
begin;
do $$
declare
 t constant uuid := '00000000-0000-0000-0000-000000000001';
 a constant uuid := '20000000-0000-0000-0000-000000000001';
 coach constant uuid := '10000000-0000-0000-0000-000000000001';
 other_coach uuid := gen_random_uuid();
 first_invite uuid := gen_random_uuid();
 second_invite uuid := gen_random_uuid();
 prepared jsonb;
 replacement jsonb;
 ticket uuid;
 decision jsonb;
 role_name text;
begin
 foreach role_name in array array['anon','authenticated'] loop
  if has_function_privilege(role_name,'private.prepare_former_athlete_exit_ticket_v1(uuid,uuid,text)','execute')
   or has_function_privilege(role_name,'private.confirm_former_athlete_exit_ticket_v1(uuid)','execute')
   or has_table_privilege(role_name,'private.former_athlete_exit_tickets_v1','select,insert,update,delete') then
   raise exception 'Ticket internals exposed to app roles';
  end if;
 end loop;

 perform set_config('request.jwt.claim.sub',coach::text,true);
 insert into public.team_invites(id,team_id,athlete_id,role,created_by,expires_at)
 values(first_invite,t,a,'parent',coach,clock_timestamp()+interval '1 hour');
 prepared := private.prepare_former_athlete_exit_ticket_v1(t,a,'graduated');
 ticket := (prepared->>'ticket')::uuid;
 if ticket is null or (prepared->>'expires_at')::timestamptz<=clock_timestamp()
    or prepared-'ticket'-'expires_at'-'impact'<>'{}'::jsonb
    or prepared->'impact'->>'requested_status' is distinct from 'graduated'
    or exists(select from private.former_athlete_exit_receipts_v1 where request_id=ticket)
 then raise exception 'Ticket preparation changed roster or leaked the private review'; end if;

 insert into auth.users(id) values(other_coach);
 insert into public.team_members(team_id,user_id,role) values(t,other_coach,'coach');
 perform set_config('request.jwt.claim.sub',other_coach::text,true);
 begin
  perform private.confirm_former_athlete_exit_ticket_v1(ticket);
  raise exception 'Another coach could confirm a ticket';
 exception when insufficient_privilege then null;
 end;
 perform set_config('request.jwt.claim.sub','',true);
 begin
  perform private.confirm_former_athlete_exit_ticket_v1(ticket);
  raise exception 'Anonymous caller could confirm a ticket';
 exception when insufficient_privilege then null;
 end;

 perform set_config('request.jwt.claim.sub',coach::text,true);
 update private.former_athlete_exit_tickets_v1 set expires_at=clock_timestamp()-interval '1 second'
  where ticket_id=ticket;
 begin
  perform private.confirm_former_athlete_exit_ticket_v1(ticket);
  raise exception 'Expired review could apply for the first time';
 exception when object_not_in_prerequisite_state then
  if sqlerrm<>'Exit ticket expired; review again' then raise; end if;
 end;
 prepared := private.prepare_former_athlete_exit_ticket_v1(t,a,'withdrawn');
 ticket := (prepared->>'ticket')::uuid;
 update public.team_invites set revoked_at=clock_timestamp() where id=first_invite;
 insert into public.team_invites(id,team_id,athlete_id,role,created_by,expires_at)
 select second_invite,team_id,athlete_id,role,created_by,expires_at
 from public.team_invites where id=first_invite;
 replacement := private.prepare_former_athlete_exit_ticket_v1(t,a,'withdrawn');
 if replacement->'impact' is distinct from prepared->'impact' then
  raise exception 'Fixture should hold identical visible counts';
 end if;
 begin
  perform private.confirm_former_athlete_exit_ticket_v1(ticket);
  raise exception 'Same-count changed review was accepted';
 exception when serialization_failure then
  if sqlerrm<>'Exit impact changed; review again' then raise; end if;
 end;
 if exists(select from private.former_athlete_exit_receipts_v1 where request_id=ticket)
    or not exists(select from public.team_invites where id=second_invite and revoked_at is null)
    or not exists(select from public.parent_links where team_id=t and athlete_id=a)
 then raise exception 'Stale exit was not atomic'; end if;

 ticket := (replacement->>'ticket')::uuid;
 decision := private.confirm_former_athlete_exit_ticket_v1(ticket);
 if decision->>'status' is distinct from 'withdrawn'
    or decision->>'already_applied' is distinct from 'false'
    or exists(select from public.parent_links where team_id=t and athlete_id=a)
    or not exists(select from public.training_logs where team_id=t and athlete_id=a)
 then raise exception 'Reviewed ticket did not apply while preserving personal records'; end if;
 update private.former_athlete_exit_tickets_v1 set expires_at=clock_timestamp()-interval '1 second'
  where ticket_id=ticket;
 decision := private.confirm_former_athlete_exit_ticket_v1(ticket);
 if decision->>'already_applied' is distinct from 'true'
    or (select count(*) from private.former_athlete_exit_receipts_v1 where request_id=ticket)<>1
 then raise exception 'Lost-response retry was not idempotent'; end if;
 update private.former_athlete_exit_tickets_v1 set expires_at=clock_timestamp()-interval '2 days'
  where ticket_id=ticket;
 begin
  perform private.confirm_former_athlete_exit_ticket_v1(ticket);
  raise exception 'Expired retry window accepted';
 exception when object_not_in_prerequisite_state then
  if sqlerrm<>'Exit ticket expired; review again' then raise; end if;
 end;
end $$;
rollback;
