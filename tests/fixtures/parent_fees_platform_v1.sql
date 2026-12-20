-- Only platform glue for the dedicated disposable GoTrue + PostgREST fixture.
-- Application policies and RPCs come from the captured legacy catalog and guard.
create role anon;
create role authenticated;
create role fixture_gateway login;
grant anon,authenticated to fixture_gateway;
create schema extensions;
create extension pgcrypto with schema extensions;
grant usage on schema auth,extensions to anon,authenticated;
create or replace function auth.uid() returns uuid language sql stable as $$
  select (nullif(current_setting('request.jwt.claims',true),'')::jsonb->>'sub')::uuid
$$;
