-- TEST ONLY: independently reviewed required Storage/auth catalog from beta116.
-- Reduced contract: only columns referenced by the candidate and effective
-- role permissions; no real auth session records, buckets or objects.
create role supabase_admin nologin;
create role supabase_storage_admin nologin;
create schema storage authorization supabase_admin;
grant usage on schema storage to postgres,anon,authenticated,service_role;
create table storage.buckets(id text not null primary key,name text not null,public boolean default false,file_size_limit bigint,allowed_mime_types text[]);
create table storage.objects(id uuid not null primary key default gen_random_uuid(),bucket_id text,name text,metadata jsonb,version text);
alter table storage.buckets owner to supabase_storage_admin;
alter table storage.objects owner to supabase_storage_admin;
alter table storage.buckets enable row level security;
alter table storage.objects enable row level security;
grant all on storage.buckets,storage.objects to postgres,service_role;
grant select,insert,update,delete on storage.buckets,storage.objects to anon,authenticated;
create table auth.sessions(id uuid not null primary key,user_id uuid not null);
alter table auth.sessions owner to supabase_auth_admin;
alter table auth.sessions enable row level security;
grant all on auth.sessions to postgres,dashboard_user;
-- Live service_role has inherited/direct full grants on existing app rows;
-- no browser privilege is changed here.
grant all on public.teams,public.team_members,public.athletes,public.parent_links to service_role;
