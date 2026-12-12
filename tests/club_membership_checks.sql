begin;
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
select set_config('trial.code',public.set_club_trial_link_042('00000000-0000-0000-0000-000000000001',true)::text,true);
set local role anon;
select public.submit_club_trial_042(current_setting('trial.code')::uuid,'Fixture Contact','fixture@example.invalid','referral');
select public.submit_club_trial_042(current_setting('trial.code')::uuid,'Changed name','FIXTURE@example.invalid');
do $$ begin
 if has_table_privilege(current_user,'public.club_trial_applications_042','select') or
    has_function_privilege(current_user,'public.set_club_trial_link_042(uuid,boolean)','execute')
 then raise exception 'Anonymous trial privilege leak'; end if;
end $$;
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000005';
do $$ begin
 if exists(select 1 from public.club_trial_applications_042) then raise exception 'Cross-team application leak'; end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
do $$ begin
 if exists(select 1 from public.club_trial_applications_042) then raise exception 'Guardian application leak'; end if;
end $$;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
do $$ begin
 if (select count(*) from public.club_trial_applications_042 where contact_name='Fixture Contact')<>1
 or (select remaining from public.club_trial_links_042)<>99 then raise exception 'Duplicate submission or quota error';end if;
 update public.club_trial_applications_042 set status='joined',athlete_id='20000000-0000-0000-0000-000000000001';
 if not exists(select 1 from public.club_trial_applications_042 where status='joined') then raise exception 'Conversion failed';end if;
end $$;
select public.set_club_trial_link_042('00000000-0000-0000-0000-000000000001',false);
set local role anon;
do $$ begin
 perform public.submit_club_trial_042(current_setting('trial.code')::uuid,'Fixture Contact','other@example.invalid');
 raise exception 'Revoked link still accepts';
exception when invalid_parameter_value then null;
end $$;
rollback;
