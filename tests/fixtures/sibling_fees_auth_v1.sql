-- Disposable synthetic fixture only, used after the legacy fee read checks.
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
insert into public.fee_courses(id,team_id,name,monthly_fee) values
 ('30000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000001','架空 フリー',20000),
 ('30000000-0000-0000-0000-000000000002','00000000-0000-0000-0000-000000000001','架空 週1',12000);
insert into public.athlete_fee_settings(team_id,athlete_id,course_id,discount_amount,payment_method) values
 ('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001','30000000-0000-0000-0000-000000000001',0,'bank'),
 ('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000002','30000000-0000-0000-0000-000000000002',0,'cash');
insert into public.fee_deadlines(team_id,payment_method,deadline_type,month_offset,deadline_day)
values ('00000000-0000-0000-0000-000000000001','bank','month_end',-1,null);
commit;
