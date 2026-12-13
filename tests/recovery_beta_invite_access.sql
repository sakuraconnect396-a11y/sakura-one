-- Included inside the isolated 0.40→0.52 transaction; no changes are committed.
create temp table saved_beta_invites(label text primary key,code uuid not null) on commit drop;
insert into saved_beta_invites
select case when revoked_at is not null then 'revoked' when used_at is not null then 'used' else 'ready' end,code
from public.team_invites where athlete_id='82000000-0000-0000-0000-000000000001';
grant select on saved_beta_invites to authenticated;
set local role anon;
do $$ begin
 if has_function_privilege(current_user,'public.accept_invite(uuid)','EXECUTE')
 then raise exception 'Anonymous invitation acceptance became possible'; end if;
end $$;
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000005';
do $$ begin
 if has_table_privilege(current_user,'public.team_invites','SELECT')
    or has_column_privilege(current_user,'public.team_invites','code','SELECT')
 then raise exception 'Another team gained read access to invite codes'; end if;
 if public.revoke_invite((select code from saved_beta_invites where label='ready'))
 then raise exception 'Another team revoked the existing invitation'; end if;
end $$;
set local request.jwt.claim.sub='81000000-0000-0000-0000-000000000001';
do $$
declare invalid_code uuid;
begin
 for invalid_code in select code from saved_beta_invites where label in ('used','revoked') loop
  begin
   perform public.accept_invite(invalid_code);
   raise exception 'Accepted a previously used or revoked invite';
  exception when raise_exception then
   if sqlerrm <> 'Invite unavailable' then raise; end if;
  end;
 end loop;
 if (select count(*) from saved_beta_invites) <> 3
 then raise exception 'Existing invitations were lost'; end if;
 if public.accept_invite((select code from saved_beta_invites where label='ready'))
    is distinct from '00000000-0000-0000-0000-000000000001'::uuid
 then raise exception 'Existing unused invitation failed after upgrade'; end if;
 if not exists(select 1 from public.athletes
  where id='82000000-0000-0000-0000-000000000001' and user_id=auth.uid())
 then raise exception 'Invitation did not link the expected athlete'; end if;
end $$;
reset role;
do $$ begin
 if not exists(select 1 from public.team_invites
  where code=(select code from saved_beta_invites where label='ready')
    and used_at is not null and used_by='81000000-0000-0000-0000-000000000001')
 then raise exception 'Successful invitation redemption was not recorded'; end if;
end $$;
