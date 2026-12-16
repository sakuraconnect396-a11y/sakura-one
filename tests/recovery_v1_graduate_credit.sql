-- Shared native PostgreSQL and PGlite regression. Disposable catalogs only.
begin;
do $$
declare
 t constant uuid := '00000000-0000-0000-0000-000000000001';
 t2 constant uuid := '00000000-0000-0000-0000-000000000002';
 rep constant uuid := '10000000-0000-0000-0000-000000000001';
 beneficiary constant uuid := '10000000-0000-0000-0000-000000000002';
 guardian constant uuid := '10000000-0000-0000-0000-000000000003';
 assistant_coach constant uuid := '10000000-0000-0000-0000-000000000004';
 other_coach constant uuid := '10000000-0000-0000-0000-000000000005';
 other_athlete constant uuid := '10000000-0000-0000-0000-000000000006';
 reassigned constant uuid := '10000000-0000-0000-0000-000000000081';
 a constant uuid := '20000000-0000-0000-0000-000000000001';
 a2 constant uuid := '22000000-0000-0000-0000-000000000081';
 a3 constant uuid := '22000000-0000-0000-0000-000000000082';
 a4 constant uuid := '22000000-0000-0000-0000-000000000083';
 a5 constant uuid := '22000000-0000-0000-0000-000000000084';
 r constant uuid := '92000000-0000-0000-0000-000000000081';
 r2 constant uuid := '92000000-0000-0000-0000-000000000082';
 r3 constant uuid := '92000000-0000-0000-0000-000000000083';
 r4 constant uuid := '92000000-0000-0000-0000-000000000084';
 r5 constant uuid := '92000000-0000-0000-0000-000000000085';
 c1 constant uuid := '93000000-0000-0000-0000-000000000081';
 c2 constant uuid := '93000000-0000-0000-0000-000000000082';
 c3 constant uuid := '93000000-0000-0000-0000-000000000083';
 c4 constant uuid := '93000000-0000-0000-0000-000000000084';
 retry jsonb;
 client name;
 review_before jsonb;
 review_after jsonb;
begin
 foreach client in array array['anon','authenticated']::name[] loop
  if has_function_privilege(client,'private.has_grow_up_graduate_credit_v1(uuid)','execute')
     or has_function_privilege(client,'private.rehearse_former_athlete_exit_correction_v1(uuid,uuid,uuid,text,text,uuid)','execute')
     or has_table_privilege(client,'private.former_athlete_exit_corrections_v1','select,insert,update,delete,truncate')
     or has_table_privilege(client,'private.grow_up_graduation_source_v1','insert,update,delete,truncate')
     or has_table_privilege(client,'private.grow_up_graduate_credits_v1','select,insert,update,delete,truncate') then
   raise exception 'Graduation configuration or eligibility exposed to clients';
  end if;
 end loop;

 update public.teams set name='Same synthetic label' where id in (t,t2);
 insert into auth.users(id) values(reassigned);
 insert into public.team_members(team_id,user_id,role) values
  (t,assistant_coach,'coach'),(t2,other_athlete,'athlete'),(t,other_athlete,'athlete'),(t,reassigned,'athlete');
 insert into public.athletes(id,team_id,user_id,name,status) values
  (a2,t2,other_athlete,'Same-name team athlete','active'),
  (a3,t,other_athlete,'Withdrawn synthetic athlete','active'),
  (a4,t,null,'No account linked','active'),
  (a5,t,guardian,'Wrong membership role','active');
 perform set_config('request.jwt.claim.sub',rep::text,true);
 review_before:=private.former_athlete_exit_review_v1(t,a,'graduated');
 begin
  perform private.rehearse_former_athlete_exit_v1(t,a,'graduated',r,review_before);
  if exists(select from private.grow_up_graduate_credits_v1) then
   raise exception 'An unconfigured team issued a credit';
  end if;
  raise exception 'Synthetic rewind' using errcode='P4311';
 exception when sqlstate 'P4311' then null;
 end;
 insert into private.grow_up_graduation_source_v1(team_id,representative_id) values(t,rep);
 begin
  perform private.rehearse_former_athlete_exit_v1(t,a,'graduated',r,review_before);
  raise exception 'Changes to source approval did not invalidate review';
 exception when serialization_failure then null;
 end;

 perform set_config('request.jwt.claim.sub',assistant_coach::text,true);
 begin
  perform private.rehearse_former_athlete_exit_v1(t,a,'graduated',r,
   private.former_athlete_exit_review_v1(t,a,'graduated'));
  raise exception 'Non-representative issued a graduation';
 exception when insufficient_privilege then
  if sqlerrm<>'Exit requires the designated representative' then raise; end if;
 end;

 perform set_config('request.jwt.claim.sub',other_coach::text,true);
 perform private.rehearse_former_athlete_exit_v1(t2,a2,'graduated',r2,
  private.former_athlete_exit_review_v1(t2,a2,'graduated'));
 perform set_config('request.jwt.claim.sub',rep::text,true);
 perform private.rehearse_former_athlete_exit_v1(t,a3,'withdrawn',r3,
  private.former_athlete_exit_review_v1(t,a3,'withdrawn'));
 perform private.rehearse_former_athlete_exit_v1(t,a4,'graduated',r4,
  private.former_athlete_exit_review_v1(t,a4,'graduated'));
 perform private.rehearse_former_athlete_exit_v1(t,a5,'graduated',r5,
  private.former_athlete_exit_review_v1(t,a5,'graduated'));
 if exists(select from private.grow_up_graduate_credits_v1) then
  raise exception 'Same-name team, withdrawal, nonathlete or unlinked account received credit';
 end if;

 review_after:=private.former_athlete_exit_review_v1(t,a,'graduated');
 begin
  perform private.rehearse_former_athlete_exit_v1(t,a,'graduated',r,review_after);
  if not private.has_grow_up_graduate_credit_v1(beneficiary) then
   raise exception 'Eligible account did not receive credit in the exit transaction';
  end if;
  raise exception 'Synthetic rollback' using errcode='P4311';
 exception when sqlstate 'P4311' then null;
 end;
 if exists(select from private.grow_up_graduate_credits_v1)
    or (select status from public.athletes where id=a) <> 'active'
    or exists(select from private.former_athlete_exit_receipts_v1 where request_id=r) then
  raise exception 'Rollback failed to undo eligibility and exit';
 end if;
 perform private.rehearse_former_athlete_exit_v1(t,a,'graduated',r,review_after);
 if not (private.rehearse_former_athlete_exit_v1(t,a,'graduated',r,review_after)->>'already_applied')::boolean
    or (select count(*) from private.grow_up_graduate_credits_v1) <> 1 then
  raise exception 'Retry created duplicate credit';
 end if;

 -- A subsequent roster relink or display-name change must not transfer it.
 update public.athletes set user_id=reassigned where id=a;
 update public.teams set name='Renamed synthetic team' where id=t;
 if not private.has_grow_up_graduate_credit_v1(beneficiary)
    or private.has_grow_up_graduate_credit_v1(other_athlete)
    or private.has_grow_up_graduate_credit_v1(reassigned)
    or private.has_grow_up_graduate_credit_v1(guardian)
    or private.has_grow_up_graduate_credit_v1(rep)
    or private.has_grow_up_graduate_credit_v1(null)
    or not exists(select from public.training_logs where athlete_id=a and team_id=t) then
  raise exception 'Account-only eligibility, privacy or record retention failed';
 end if;

 -- An exact correction may revoke an existing award without reactivating
 -- a former athlete, and must not be available to another coach.
 perform set_config('request.jwt.claim.sub',assistant_coach::text,true);
 begin
  perform private.rehearse_former_athlete_exit_correction_v1(t,a,r,'withdrawn','classification_error',c1);
  raise exception 'Nonrepresentative corrected an exit';
 exception when insufficient_privilege then null;
 end;
 perform set_config('request.jwt.claim.sub',other_coach::text,true);
 begin
  perform private.rehearse_former_athlete_exit_correction_v1(t2,a2,r2,'withdrawn','classification_error',c1);
  raise exception 'Same-name team corrected an exit';
 exception when insufficient_privilege then null;
 end;
 perform set_config('request.jwt.claim.sub',rep::text,true);
 begin
  perform private.rehearse_former_athlete_exit_correction_v1(t,a,r,'withdrawn','classification_error',c1);
  if private.has_grow_up_graduate_credit_v1(beneficiary)
     or (select status from public.athletes where id=a)<>'withdrawn' then
   raise exception 'Correction did not revoke the effective credit';
  end if;
  raise exception 'Synthetic rewind' using errcode='P4311';
 exception when sqlstate 'P4311' then null;
 end;
 if not private.has_grow_up_graduate_credit_v1(beneficiary)
    or exists(select from private.former_athlete_exit_corrections_v1)
    or (select status from public.athletes where id=a)<>'graduated' then
  raise exception 'Correction rollback did not restore status and eligibility';
 end if;
 perform private.rehearse_former_athlete_exit_correction_v1(t,a,r,'withdrawn','classification_error',c1);
 retry:=private.rehearse_former_athlete_exit_correction_v1(t,a,r,'withdrawn','classification_error',c1);
 if not (retry->>'already_applied')::boolean or (retry->>'superseded')::boolean
    or private.has_grow_up_graduate_credit_v1(beneficiary)
    or not exists(select from private.grow_up_graduate_credits_v1 where request_id=r) then
  raise exception 'Revocation retry or original award preservation failed';
 end if;
 begin
  perform private.rehearse_former_athlete_exit_correction_v1(t,a,r,'withdrawn','reviewed_evidence',c1);
  raise exception 'Conflicting request replay was allowed';
 exception when invalid_parameter_value then null;
 end;
 begin
  perform private.rehearse_former_athlete_exit_correction_v1(t,a,r,'graduated','classification_error',c2);
  raise exception 'Stale decision was accepted';
 exception when serialization_failure then null;
 end;
 begin
  perform private.rehearse_former_athlete_exit_correction_v1(t,a,c1,'graduated','classification_error',c2);
  raise exception 'Relinked athlete got a corrected award';
 exception when serialization_failure then null;
 end;

 -- Once the original account is again the subject, a reviewed correction
 -- may grant it. Replays of superseded requests report current truth.
 update public.athletes set user_id=beneficiary where id=a;
 perform private.rehearse_former_athlete_exit_correction_v1(t,a,c1,'graduated','reviewed_evidence',c2);
 retry:=private.rehearse_former_athlete_exit_correction_v1(t,a,r,'withdrawn','classification_error',c1);
 if not private.has_grow_up_graduate_credit_v1(beneficiary)
    or retry->>'status' is distinct from 'graduated'
    or (retry->>'superseded')::boolean is distinct from true
    or (select count(*) from private.former_athlete_exit_corrections_v1 where exit_request_id=r)<>2 then
  raise exception 'Restoration or append-only audit failed';
 end if;
 begin
  update public.athletes set status='withdrawn' where id=a;
  raise exception 'Earlier correction authorized a legacy direct write';
 exception when insufficient_privilege then null;
 end;
 begin
  -- Use the synthetic second coach: the original coach has existing
  -- reflection-manager foreign keys in the restored catalog.
  update private.grow_up_graduation_source_v1 set representative_id=assistant_coach where team_id=t;
  update public.team_members set role='athlete' where team_id=t and user_id=assistant_coach;
  perform set_config('request.jwt.claim.sub',assistant_coach::text,true);
  begin
   perform private.rehearse_former_athlete_exit_correction_v1(t,a3,r3,'graduated','classification_error',c3);
   raise exception 'Representative without current coach role corrected an exit';
  exception when insufficient_privilege then null;
  end;
  raise exception 'Synthetic restore coach role' using errcode='P4311';
 exception when sqlstate 'P4311' then null;
 end;
 perform private.rehearse_former_athlete_exit_correction_v1(t,a3,r3,'graduated','classification_error',c3);
 perform private.rehearse_former_athlete_exit_correction_v1(t,a4,r4,'withdrawn','classification_error',c4);
 if not private.has_grow_up_graduate_credit_v1(other_athlete)
    or private.has_grow_up_graduate_credit_v1(reassigned)
    or exists(select from public.parent_links where team_id=t and athlete_id=a)
    or not exists(select from public.training_logs where athlete_id=a and team_id=t) then
  raise exception 'Original beneficiary, no relinking and record retention failed';
 end if;
end $$;
rollback;
