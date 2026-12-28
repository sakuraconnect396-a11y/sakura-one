-- ISOLATED FIXTURE ONLY: mock Vault & net provider contracts, not encryption
-- at rest or actual HTTP. No live secrets, messages or network calls.
create schema vault;
create table vault.secrets(id uuid primary key default gen_random_uuid(),name text unique,secret text);
create view vault.decrypted_secrets as select id,name,secret decrypted_secret from vault.secrets;
create function vault.create_secret(new_secret text,new_name text default null,new_description text default '',new_key_id uuid default null)
returns uuid language sql security definer set search_path='' as $$
 insert into vault.secrets(name,secret) values(new_name,new_secret) returning id
$$;
revoke all on schema vault from public,anon,authenticated;
revoke all on vault.secrets,vault.decrypted_secrets from public,anon,authenticated;
revoke all on function vault.create_secret(text,text,text,uuid) from public,anon,authenticated;
grant usage on schema vault to service_role;
grant select on vault.secrets,vault.decrypted_secrets to service_role;
grant execute on function vault.create_secret(text,text,text,uuid) to service_role;
create schema net;
create table net.http_request_queue(id bigint generated always as identity primary key,url text,headers jsonb,body jsonb,timeout_milliseconds integer);
create function net.http_post(url text,body jsonb default '{}',params jsonb default '{}',headers jsonb default '{"Content-Type":"application/json"}',timeout_milliseconds int default 2000)
returns bigint language sql security definer set search_path='' as $$
 insert into net.http_request_queue(url,headers,body,timeout_milliseconds) values(url,headers,body,timeout_milliseconds) returning id
$$;
revoke all on schema net from public,anon,authenticated,service_role;
revoke all on net.http_request_queue from public,anon,authenticated,service_role;
revoke all on function net.http_post(text,jsonb,jsonb,jsonb,int) from public,anon,authenticated,service_role;
