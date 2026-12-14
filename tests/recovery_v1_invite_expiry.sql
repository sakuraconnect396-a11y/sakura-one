-- Disposable catalog only. Separate from the beta rehearsal transaction.
begin;
insert into public.athletes(id,team_id,status,name)
values ('92000000-0000-0000-0000-000000000001','00000000-0000-0000-0000-000000000001','active','Fixture sibling');
create temp table invite_cases(label text primary key, code uuid) on commit drop;
grant select,insert on invite_cases to authenticated;
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000001';
insert into invite_cases
select label,public.create_invite('00000000-0000-0000-0000-000000000001',
 '92000000-0000-0000-0000-000000000001',role)
from (values ('expired_parent','parent'),('expired_self','athlete'),('valid_parent','parent'),('late_parent','parent')) cases(label,role);
reset role;
-- The transaction started while the invite was valid. Reproduce the clock
-- after a lock wait without depending on wall-clock sleeps in CI.
update public.team_invites set expires_at=clock_timestamp()
where code in (select code from invite_cases where label like 'expired%');
-- Also cross the deadline after the first check, during the link write.
-- Sequence increments survive the expected exception, proving the write was attempted.
create temp sequence late_attempt;
create function pg_temp.hold_parent_link() returns trigger language plpgsql as $$
begin
 perform nextval('pg_temp.late_attempt');
 perform pg_sleep_until(current_setting('test.invite_deadline')::timestamptz);
 return new;
end $$;
create trigger hold_fixture_link before insert on public.parent_links
 for each row execute function pg_temp.hold_parent_link();
update public.team_invites set expires_at=clock_timestamp()+interval '1 second'
where code=(select code from invite_cases where label='late_parent')
returning set_config('test.invite_deadline',expires_at::text,true);
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000004';
do $$
declare candidate uuid;
begin
 for candidate in select code from invite_cases where label<>'valid_parent' order by label desc loop
  begin
   perform public.accept_invite(candidate);
   raise exception 'Accepted an invitation expired during the transaction';
  exception when raise_exception then
   if sqlerrm <> 'Invite unavailable' then raise; end if;
  end;
 end loop;
end $$;
reset role;
drop trigger hold_fixture_link on public.parent_links;
do $$begin
 if not (select is_called from pg_temp.late_attempt) then
   raise exception 'Late-expiry fixture did not exercise the link write';
 end if;
 if exists(select from public.team_invites where code in (select code from invite_cases)
           and (used_at is not null or used_by is not null))
    or exists(select from public.athletes where id='92000000-0000-0000-0000-000000000001' and user_id is not null)
    or exists(select from public.parent_links where athlete_id='92000000-0000-0000-0000-000000000001')
    or exists(select from public.team_members where team_id='00000000-0000-0000-0000-000000000001'
       and user_id='10000000-0000-0000-0000-000000000004' and role in ('athlete','parent'))
 then raise exception 'Expired code left account bindings'; end if;
end $$;
set local role authenticated;
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000003';
select public.accept_invite((select code from invite_cases where label='valid_parent'));
set local request.jwt.claim.sub='10000000-0000-0000-0000-000000000004';
do $$begin
 perform public.accept_invite((select code from invite_cases where label='valid_parent'));
 raise exception 'Second parent reused a code';
exception when raise_exception then
 if sqlerrm <> 'Invite unavailable' then raise; end if;
end $$;
reset role;
do $$begin
 if (select count(*) from public.parent_links where parent_user_id='10000000-0000-0000-0000-000000000003'
     and athlete_id in ('20000000-0000-0000-0000-000000000001','92000000-0000-0000-0000-000000000001'))<>2
    or exists(select from public.parent_links where athlete_id='92000000-0000-0000-0000-000000000001'
              and parent_user_id='10000000-0000-0000-0000-000000000004')
 then raise exception 'Sibling or second-parent binding mismatch'; end if;
end $$;
rollback;
