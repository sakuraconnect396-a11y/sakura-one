-- Minimal actual-shape staff permission fixture; no real staff data.
create schema private;
create table public.staff_permissions_040(
 team_id uuid not null references public.teams on delete cascade,
 user_id uuid not null references auth.users on delete cascade,
 role text not null check(role in ('director','coach','trainer','manager','admin')),
 dashboard_read boolean not null default false,
 feedback_read boolean not null default false,
 feedback_create boolean not null default false,
 feedback_edit boolean not null default false,
 primary key(team_id,user_id),
 check(not(feedback_create or feedback_edit) or feedback_read)
);
create function private.wellness_staff_allowed_039(t uuid,u uuid) returns boolean language sql stable security definer set search_path=''
as $$select not exists(select 1 from public.team_members m where m.user_id=u and m.role in ('athlete','parent'))
 or exists(select 1 from public.team_members m where m.team_id=t and m.user_id=u and m.role='coach')$$;
create function private.staff_capability_040(t uuid, capability text) returns boolean language sql stable security definer set search_path=''
as $$select coalesce((select case capability when 'dashboard' then p.dashboard_read when 'read' then p.feedback_read
  when 'create' then p.feedback_create when 'edit' then p.feedback_edit else false end
  from public.staff_permissions_040 p where p.team_id=t and p.user_id=auth.uid()),false)
  and private.wellness_staff_allowed_039(t,auth.uid())$$;
revoke all on schema private from public;
grant usage on schema private to authenticated;
revoke all on function private.wellness_staff_allowed_039(uuid,uuid),private.staff_capability_040(uuid,text) from public;
grant execute on function private.wellness_staff_allowed_039(uuid,uuid),private.staff_capability_040(uuid,text) to authenticated;
alter table public.staff_permissions_040 enable row level security;
grant select,insert,delete on public.staff_permissions_040 to authenticated;
create policy staff_permissions_manage_040 on public.staff_permissions_040 for all to authenticated
 using(public.is_team_coach(team_id)) with check(public.is_team_coach(team_id) and private.wellness_staff_allowed_039(team_id,user_id));
create policy staff_permissions_own_040 on public.staff_permissions_040 for select to authenticated using(user_id=auth.uid());
-- Model the verified live monthly fee coach/parent policy boundary; not the billing RPC.
create table public.fixture_fee(team_id uuid references teams, amount int);
alter table public.fixture_fee enable row level security;
grant select on public.fixture_fee to authenticated;
create policy fee_coach_read on public.fixture_fee for select to authenticated using(public.is_team_coach(team_id));
insert into auth.users(id,email,email_confirmed_at) select
 ('00000000-0000-4000-8000-'||lpad(n::text,12,'0'))::uuid, 'fictional-'||n::text||'@example.invalid',now()
 from generate_series(101,108) n;
