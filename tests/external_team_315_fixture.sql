-- Minimal disposable fixture: reviewed live catalog column/PK/FK shapes and
-- team SELECT/coach UPDATE policies. Not a full Supabase replay.
create role anon nologin;
create role authenticated nologin;
create role service_role nologin bypassrls;
create schema auth;
create table auth.users(
 id uuid primary key, email varchar, email_confirmed_at timestamptz,
 banned_until timestamptz, deleted_at timestamptz, is_anonymous boolean not null default false
);
create function auth.uid() returns uuid language sql stable as $$
 select nullif(current_setting('request.jwt.claim.sub',true),'')::uuid
$$;
grant usage on schema auth to authenticated,anon;
grant execute on function auth.uid() to authenticated,anon;
create table public.teams(
 id uuid primary key default gen_random_uuid(),name text not null,
 created_at timestamptz not null default now(),record_approval_required boolean not null default true,
 direct_chat_enabled boolean not null default false, album_member_upload_enabled boolean not null default false,
 album_storage_limit_bytes bigint not null default 104857600
);
create table public.team_members(
 team_id uuid references public.teams not null, user_id uuid references auth.users not null,
 role text not null check (role in ('coach','athlete','parent')),
 created_at timestamptz not null default now(),primary key(team_id,user_id,role)
);
create table public.training_team_settings(
 team_id uuid primary key references public.teams,
 team_kind text not null default 'club',show_fees boolean not null default true,
 show_guardians boolean not null default true,
 morning_fields text[] not null default array['condition','sleep_hours','sleep_quality','fatigue','soreness','resting_hr','hrv','pain','comment']
);
create function public.is_team_coach(tid uuid) returns boolean language sql stable security definer set search_path=''
as $$select exists(select 1 from public.team_members where team_id=tid and user_id=auth.uid() and role='coach')$$;
create function public.is_team_member(tid uuid) returns boolean language sql stable security definer set search_path=''
as $$select exists(select 1 from public.team_members where team_id=tid and user_id=auth.uid())$$;
revoke all on function public.is_team_member(uuid),public.is_team_coach(uuid) from public;
grant execute on function public.is_team_member(uuid),public.is_team_coach(uuid) to authenticated;
alter table public.teams enable row level security;
alter table public.team_members enable row level security;
alter table public.training_team_settings enable row level security;
grant select(id,name) on teams to authenticated;
grant select(team_id,user_id,role) on team_members to authenticated;
grant select,insert on training_team_settings to authenticated;
create policy team_read on teams for select to authenticated using (public.is_team_member(id));
create policy team_coach_update on teams for update to authenticated using (public.is_team_coach(id)) with check(public.is_team_coach(id));
create policy own_membership on team_members for select to authenticated using (user_id=auth.uid() or public.is_team_coach(team_id));
create policy settings_coach on training_team_settings for all to authenticated using(public.is_team_coach(team_id)) with check(public.is_team_coach(team_id));
create policy settings_member on training_team_settings for select to authenticated using(public.is_team_member(team_id));
-- Synthetic authenticated identities and existing unrelated team and membership.
insert into auth.users(id,email,email_confirmed_at,banned_until,deleted_at,is_anonymous) values
 ('00000000-0000-4000-8000-000000000001','manager@example.invalid',now(),null,null,false),
 ('00000000-0000-4000-8000-000000000002','other@example.invalid',now(),null,null,false),
 ('00000000-0000-4000-8000-000000000003','unconfirmed@example.invalid',null,null,null,false),
 ('00000000-0000-4000-8000-000000000004','banned@example.invalid',now(),now()+interval '1 day',null,false),
 ('00000000-0000-4000-8000-000000000005','deleted@example.invalid',now(),null,now(),false),
 ('00000000-0000-4000-8000-000000000006','anonymous@example.invalid',now(),null,null,true),
 ('00000000-0000-4000-8000-000000000007','parent@example.invalid',now(),null,null,false),
 ('00000000-0000-4000-8000-000000000008','athlete@example.invalid',now(),null,null,false);
insert into teams(id,name) values ('00000000-0000-4000-8000-000000000010','既存の架空チーム');
insert into team_members(team_id,user_id,role) values
 ('00000000-0000-4000-8000-000000000010','00000000-0000-4000-8000-000000000002','coach'),
 ('00000000-0000-4000-8000-000000000010','00000000-0000-4000-8000-000000000007','parent'),
 ('00000000-0000-4000-8000-000000000010','00000000-0000-4000-8000-000000000008','athlete');
