-- Minimal Supabase platform definitions for disposable PostgreSQL only.
create role anon;
create role authenticated;
create schema auth;
create schema extensions;
create extension pgcrypto with schema extensions;
grant usage on schema auth,extensions to anon,authenticated;
create table auth.users(id uuid primary key, raw_user_meta_data jsonb);
create function auth.uid() returns uuid language sql stable as $$
 select nullif(current_setting('request.jwt.claim.sub',true),'')::uuid
$$;
insert into auth.users(id)
select ('10000000-0000-0000-0000-' || lpad(i::text,12,'0'))::uuid
from generate_series(1,6) i;
