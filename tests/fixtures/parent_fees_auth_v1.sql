-- Standalone synthetic local Auth fixture; never a migration.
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

insert into auth.users (id,instance_id,aud,role,email,encrypted_password,email_confirmed_at,
  raw_app_meta_data,confirmation_token,recovery_token,email_change_token_new,email_change,created_at,updated_at)
select ('10000000-0000-0000-0000-'||lpad(i::text,12,'0'))::uuid,
  '00000000-0000-0000-0000-000000000000','authenticated','authenticated',
  'fees-test-'||i||'@example.invalid',extensions.crypt('synthetic-fees-password',extensions.gen_salt('bf')),
  now(),'{"provider":"email","providers":["email"]}','','','','',now(),now()
from generate_series(1,6) i;

insert into auth.identities (provider_id,user_id,identity_data,provider,created_at,updated_at)
select id::text,id,jsonb_build_object('sub',id,'email',email,'email_verified',true),'email',now(),now()
from auth.users where email like 'fees-test-%@example.invalid';

insert into public.teams(id,name) values
 ('00000000-0000-0000-0000-000000000001','Synthetic Fee Club'),
 ('00000000-0000-0000-0000-000000000002','Synthetic Other Club');
insert into public.team_members(team_id,user_id,role) values
 ('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000001','coach'),
 ('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000002','athlete'),
 ('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000003','parent'),
 ('00000000-0000-0000-0000-000000000002','10000000-0000-0000-0000-000000000005','coach'),
 ('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000006','coach');
insert into public.athletes(id,team_id,user_id,status,name) values
 ('20000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000002','active','架空 あおい'),
 ('20000000-0000-0000-0000-000000000002','00000000-0000-0000-0000-000000000001',null,'active','架空 さくら'),
 ('20000000-0000-0000-0000-000000000003','00000000-0000-0000-0000-000000000001',null,'active','架空 つばき'),
 ('20000000-0000-0000-0000-000000000004','00000000-0000-0000-0000-000000000002',null,'active','架空 ひなた');
insert into public.parent_links(team_id,athlete_id,parent_user_id)
select team_id,id,'10000000-0000-0000-0000-000000000003'
from public.athletes where id in ('20000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000002');
insert into public.monthly_fees(id,team_id,athlete_id,billing_month,course_name,base_amount,discount_amount,payment_method,due_date,payment_status)
values
 ('90000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001',
  '2026-12-01','架空コース',12500,500,'bank','2026-11-30','unpaid'),
 ('90000000-0000-0000-0000-000000000002','00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000002',
  '2026-12-01','架空コース',10000,10000,'cash',null,'waived'),
 ('90000000-0000-0000-0000-000000000003','00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000003',
  '2026-12-01','架空コース',9000,0,'cash',null,'unpaid'),
 ('90000000-0000-0000-0000-000000000004','00000000-0000-0000-0000-000000000002','20000000-0000-0000-0000-000000000004',
  '2026-12-01','架空コース',8000,0,'cash',null,'unpaid');
commit;
