-- Empty disposable PostgreSQL database only. Never use on Supabase live projects.
\set ON_ERROR_STOP on
do $$ begin
 if current_database()<>'upgraded_restore' or current_setting('sakura.isolated_beta_fixture',true) is distinct from 'true' or to_regclass('public.teams') is not null then raise exception 'Empty isolated restore required'; end if;
end $$;
create schema auth;
create schema private;
create schema storage;
create table auth.users(id uuid primary key);
create function auth.uid() returns uuid language sql stable as $$ select nullif(current_setting('request.jwt.claim.sub',true),'')::uuid $$;
create table public.teams(id uuid primary key);
create table public.team_members(team_id uuid references public.teams(id),user_id uuid references auth.users(id),role text not null,primary key(team_id,user_id));
create function public.is_team_member(t uuid) returns boolean language sql stable security definer set search_path='' as $$ select exists(select 1 from public.team_members where team_id=t and user_id=auth.uid()) $$;
create function public.is_team_coach(t uuid) returns boolean language sql stable security definer set search_path='' as $$ select exists(select 1 from public.team_members where team_id=t and user_id=auth.uid() and role='coach') $$;
create table storage.buckets(id text primary key,name text not null,public boolean not null);
create table storage.objects(bucket_id text references storage.buckets(id),name text,metadata jsonb,primary key(bucket_id,name));
alter table storage.objects enable row level security;
grant usage on schema auth,storage to authenticated,anon;
grant select on public.teams,storage.objects to authenticated;
-- Roles anon/authenticated must be created by disposable cluster bootstrap.
-- This models only required platform interfaces, not actual Supabase behavior.
