-- TEST ONLY: independently reviewed beta112 fee catalog delta.
-- Requires repository replay, platform reconciliation, ranking cutover and
-- the existing weekly/settings/issuance/fee-confirmation/reflection migrations.
grant execute on function public.cancel_fee_confirmation(uuid,uuid),public.confirm_monthly_fees(uuid,uuid[]),public.generate_monthly_fees(uuid,date) to service_role;
-- Existing fee visibility: coach/linked guardian only for individual fees.
alter policy fee_settings_member on public.athlete_fee_settings using (
 exists(select 1 from public.team_members m join public.parent_links p
 on p.team_id=m.team_id and p.parent_user_id=m.user_id
 where m.user_id=auth.uid() and m.role='parent' and m.team_id=athlete_fee_settings.team_id and p.athlete_id=athlete_fee_settings.athlete_id)
);
alter policy monthly_fees_member_read on public.monthly_fees using (
 exists(select 1 from public.team_members m join public.parent_links p
 on p.team_id=m.team_id and p.parent_user_id=m.user_id
 where m.user_id=auth.uid() and m.role='parent' and m.team_id=monthly_fees.team_id and p.athlete_id=monthly_fees.athlete_id)
);
alter policy fee_courses_member on public.fee_courses using (
 active and exists(select 1 from public.team_members m
 where m.team_id=fee_courses.team_id and m.user_id=auth.uid() and m.role='parent')
);
alter policy fee_deadlines_member on public.fee_deadlines using (
 exists(select 1 from public.team_members m where m.team_id=fee_deadlines.team_id and m.user_id=auth.uid() and m.role='parent')
);
-- Narrow broad table grants to explicit equivalent column grants matching
-- provider configuration; no existing permission is expanded.
do $fixture$
declare tbl text; perm text; cols text;
begin
 foreach tbl in array array['athlete_fee_settings','fee_courses','fee_deadlines','monthly_fees'] loop
  foreach perm in array array['select','insert','update'] loop
   if has_table_privilege('authenticated','public.'||tbl,perm) then
    select string_agg(quote_ident(attname),',' order by attnum) into cols
    from pg_attribute where attrelid=('public.'||tbl)::regclass and attnum>0 and not attisdropped
      and has_column_privilege('authenticated',attrelid,attnum,perm);
    execute format('revoke %s on public.%I from authenticated',perm,tbl);
    if cols is not null then execute format('grant %s(%s) on public.%I to authenticated',perm,cols,tbl);end if;
   end if;
  end loop;
 end loop;
end $fixture$;
-- Existing notification trigger is parent-only and must not be replaced by the
-- earlier athlete+guardian trigger. No real notification data is copied.
create function public.notify_fee_guardians_037()
returns trigger language plpgsql security definer set search_path='' as $function$
begin
 if old.payment_status is distinct from new.payment_status then
 insert into public.notifications(team_id,user_id,notification_type,title,body,reference_id)
 select distinct new.team_id,m.user_id,'fee','月謝の支払い状況が更新されました','アプリ内で詳細をご確認ください。',new.id
 from public.team_members m join public.parent_links p on p.team_id=m.team_id and p.parent_user_id=m.user_id
 where m.team_id=new.team_id and p.athlete_id=new.athlete_id and m.role='parent' and m.user_id is distinct from auth.uid();
 end if;
 return new;
end $function$;
revoke all on function public.notify_fee_guardians_037() from public,anon,authenticated;
grant execute on function public.notify_fee_guardians_037() to service_role;
drop trigger notify_fee_status on public.monthly_fees;
create trigger notify_fee_status after update on public.monthly_fees for each row execute function public.notify_fee_guardians_037();
