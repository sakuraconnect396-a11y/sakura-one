-- Shared catalog and PGlite test. Synthetic accounts, no delivery, roll back.
begin;
create function pg_temp.exit_attendance_fee_case() returns void language plpgsql as $$
declare
 t constant uuid := '00000000-0000-0000-0000-000000000001';
 rep constant uuid := '10000000-0000-0000-0000-000000000001';
 self constant uuid := '10000000-0000-0000-0000-000000000002';
 parent constant uuid := '10000000-0000-0000-0000-000000000003';
 other constant uuid := '10000000-0000-0000-0000-000000000005';
 former constant uuid := '20000000-0000-0000-0000-000000000001';
 sibling constant uuid := '20000000-0000-0000-0000-000000000971';
 course constant uuid := '97000000-0000-0000-0000-000000000001';
 old_event constant uuid := '97000000-0000-0000-0000-000000000002';
 new_event constant uuid := '97000000-0000-0000-0000-000000000003';
 new_month constant date := '2098-10-01';
 old_month constant date := '2098-09-01';
 old_fee uuid;
 sibling_fee uuid;
 mark uuid;
 changed int;
 kind text;
begin
 foreach kind in array array['graduated','withdrawn'] loop
  begin
   insert into public.athletes(id,team_id,status,name) values(sibling,t,'active','Fictional sibling');
   insert into public.parent_links(team_id,athlete_id,parent_user_id) values(t,sibling,parent);
   insert into public.fee_courses(id,team_id,name,monthly_fee) values(course,t,'Fictional course',8000);
   insert into public.athlete_fee_settings(team_id,athlete_id,course_id,payment_method)
   values(t,former,course,'bank'),(t,sibling,course,'bank');
   insert into public.team_events(id,team_id,title,event_type,event_date,attendance_required)
   values(old_event,t,'Fictional past practice','practice','2098-09-01',true),
    (new_event,t,'Fictional later practice','practice','2098-10-01',true);

   set local role authenticated;
   perform set_config('request.jwt.claim.sub',rep::text,true);
   if public.register_event_athletes(t,old_event,array[former,sibling]) is distinct from 2
      or public.generate_monthly_fees(t,old_month) is distinct from 2 then
    raise exception 'Pre-exit registration or billing baseline failed';
   end if;
   select id into strict old_fee from public.monthly_fees where team_id=t and athlete_id=former and billing_month=old_month;
   select id into strict sibling_fee from public.monthly_fees where team_id=t and athlete_id=sibling and billing_month=old_month;

   perform set_config('request.jwt.claim.sub',self::text,true);
   if not exists(select from public.monthly_fees where id=old_fee) then
    raise exception 'Original athlete did not start with own billing access';
   end if;
   update public.event_attendance set status='absent',reason='Fictional absence'
   where team_id=t and event_id=old_event and athlete_id=former;
   get diagnostics changed=row_count;
   if changed<>1 then raise exception 'Original athlete could not answer'; end if;

   reset role;
   perform set_config('request.jwt.claim.sub',rep::text,true);
   perform private.rehearse_former_athlete_exit_v1(t,former,kind,
    '97000000-0000-0000-0000-000000000004',private.former_athlete_exit_review_v1(t,former,kind));

   set local role authenticated;
   perform set_config('request.jwt.claim.sub',self::text,true);
   update public.event_attendance set status='attending',reason=null
   where team_id=t and event_id=old_event and athlete_id=former;
   get diagnostics changed=row_count;
   if changed<>0 or exists(select from public.monthly_fees where id=old_fee)
      or exists(select from public.event_attendance where team_id=t and event_id=old_event and athlete_id=former) then
    raise exception 'Former athlete retained attendance or billing rights';
   end if;
   perform set_config('request.jwt.claim.sub',parent::text,true);
   update public.event_attendance set status='attending',reason=null
   where team_id=t and event_id=old_event and athlete_id=former;
   get diagnostics changed=row_count;
   if changed<>0 or exists(select from public.monthly_fees where id=old_fee)
      or not exists(select from public.monthly_fees where id=sibling_fee) then
    raise exception 'Guardian billing or attendance scope changed incorrectly';
   end if;
   update public.event_attendance set status='absent',reason='Fictional sibling absence'
   where team_id=t and event_id=old_event and athlete_id=sibling;
   get diagnostics changed=row_count;
   if changed<>1 then raise exception 'Guardian lost sibling attendance access'; end if;

   perform set_config('request.jwt.claim.sub',other::text,true);
   if exists(select from public.monthly_fees where id in (old_fee,sibling_fee))
      or exists(select from public.event_attendance where team_id=t and event_id=old_event) then
    raise exception 'Unrelated coach can see records';
   end if;

   perform set_config('request.jwt.claim.sub',rep::text,true);
   if public.register_event_athletes(t,new_event,array[former,sibling]) is distinct from 1 then
    raise exception 'New attendance did not select exactly one active sibling';
   end if;
   if public.generate_monthly_fees(t,new_month) is distinct from 1 then
    raise exception 'New monthly billing did not select exactly one active sibling';
   end if;
   if public.register_event_athletes(t,new_event,array[former,sibling]) is distinct from 0
      or public.generate_monthly_fees(t,new_month) is distinct from 0 then
    raise exception 'Repeat attendance or billing generation created duplicates';
   end if;
   if exists(select from public.monthly_fees where team_id=t and athlete_id=former and billing_month=new_month)
      or exists(select from public.event_attendance where team_id=t and event_id=new_event and athlete_id=former)
      or not exists(select from public.monthly_fees where team_id=t and athlete_id=sibling and billing_month=new_month)
      or not exists(select from public.event_attendance where team_id=t and event_id=new_event and athlete_id=sibling)
      or not exists(select from public.event_attendance where team_id=t and event_id=old_event
                     and athlete_id=former and status='absent' and reason='Fictional absence') then
    raise exception 'New attendance or billing included a former athlete, or old history changed';
   end if;
   if public.confirm_monthly_fees(t,array[old_fee,sibling_fee]) is distinct from 2 then
    raise exception 'Historical fee batch was rejected';
   end if;
   if not exists(select from public.monthly_fees where id=old_fee and payment_status='paid') then
    raise exception 'Approved historical payment administration was lost';
   end if;

   reset role;
   select id into strict mark from public.competition_records where team_id=t and athlete_id=former
     and competition_name='Fixture meet';
   update public.competition_records set approval_status='rejected' where id=mark;
   if exists(select from public.notifications where team_id=t and reference_id in (old_fee,mark))
      or not exists(select from public.notifications where team_id=t and reference_id=sibling_fee and user_id=parent) then
    raise exception 'Former-record notice was enqueued or active sibling notice was lost';
   end if;
   raise exception 'Rewind fictional scenario' using errcode='P7315';
  exception when sqlstate 'P7315' then null;
  end;
 end loop;
end $$;
select pg_temp.exit_attendance_fee_case();
rollback;
