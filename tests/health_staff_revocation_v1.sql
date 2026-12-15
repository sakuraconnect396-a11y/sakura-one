-- Run only in a disposable PostgreSQL database, as its owner.
-- psql -X -v ON_ERROR_STOP=1 -f tests/health_staff_revocation_v1.sql
-- Requires an empty database named health_staff_revocation_test.
do $$ begin
 if current_database() <> 'health_staff_revocation_test'
 or to_regnamespace('private') is not null
 or to_regclass('public.team_members') is not null
 then raise exception 'Disposable empty test database required'; end if;
end $$;
create schema private;
create table public.team_members(team_id uuid,user_id uuid,role text);
create table public.staff_permissions_040(team_id uuid,user_id uuid);
create table public.wellness_staff(team_id uuid,athlete_id uuid,user_id uuid);
create function private.wellness_staff_allowed_039(t uuid,u uuid)
returns boolean language sql stable as $$ select true $$;
\ir ../drafts/health_staff_revocation_v1.sql
begin;
do $test$
declare
 t uuid := '00000000-0000-0000-0000-000000000001';
 other_team uuid := '00000000-0000-0000-0000-000000000002';
 u uuid := '00000000-0000-0000-0000-000000000003';
begin
 insert into public.team_members values(t,u,'coach');
 if private.wellness_staff_allowed_039(t,u) is distinct from true then raise exception 'Current coach denied'; end if;
 if private.wellness_staff_allowed_039(other_team,u) is distinct from false then raise exception 'Cross-team access'; end if;
 delete from public.team_members where team_id=t and user_id=u;
 insert into public.wellness_staff values(t,u,u);
 if private.wellness_staff_allowed_039(t,u) is distinct from false then raise exception 'Former coach retains access'; end if;
 insert into public.staff_permissions_040 values(t,u);
 if private.wellness_staff_allowed_039(t,u) is distinct from true then raise exception 'Registered specialist denied'; end if;
 insert into public.team_members values(other_team,u,'parent');
 if private.wellness_staff_allowed_039(t,u) is distinct from false then raise exception 'Existing parent restriction lost'; end if;
 delete from public.team_members where user_id=u;
 delete from public.staff_permissions_040 where team_id=t and user_id=u;
 if private.wellness_staff_allowed_039(t,u) is distinct from false then raise exception 'Former specialist retains access'; end if;
 if private.wellness_staff_allowed_039(t,null) is distinct from false then raise exception 'Null identity allowed'; end if;
 if private.wellness_staff_allowed_039(null,u) is distinct from false then raise exception 'Null team allowed'; end if;
end
$test$;
rollback;
-- Fixture schema remains in disposable DB; destroy database after test.
