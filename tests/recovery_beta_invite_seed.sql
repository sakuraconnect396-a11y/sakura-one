-- Disposable catalog fixture only: create invitations using the 0.40 RPCs.
begin;
insert into auth.users(id) values
 ('81000000-0000-0000-0000-000000000001'),
 ('81000000-0000-0000-0000-000000000002');
insert into public.athletes(id,team_id,status,name,event,grade) values
 ('82000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000001','active','Beta invite fixture','100m','中1');
create temp table fixture_invite_codes(label text primary key, code uuid not null) on commit drop;
grant select,insert on fixture_invite_codes to authenticated;
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
insert into fixture_invite_codes
select label,public.create_invite('00000000-0000-0000-0000-000000000001','82000000-0000-0000-0000-000000000001',role)
from (values ('ready','athlete'),('revoked','parent'),('used','parent')) as invites(label,role);
do $$ begin
 if not public.revoke_invite((select code from fixture_invite_codes where label='revoked'))
 then raise exception 'Failed to prepare revoked invite'; end if;
end $$;
set local request.jwt.claim.sub='81000000-0000-0000-0000-000000000002';
do $$ begin
 if public.accept_invite((select code from fixture_invite_codes where label='used'))
    is distinct from '00000000-0000-0000-0000-000000000001'::uuid
 then raise exception 'Failed to prepare used invite'; end if;
end $$;
commit;
