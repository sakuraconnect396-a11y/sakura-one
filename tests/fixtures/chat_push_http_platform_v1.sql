-- Isolated provider fixture only: requests never leave the local DB.
create type extensions.http_header as (field varchar,value varchar);
create type extensions.http_request as (method varchar,uri varchar,headers extensions.http_header[],content_type varchar,content varchar);
create type extensions.http_response as (status int,content_type varchar,headers extensions.http_header[],content varchar);
create table private.fixture_http_calls(method text,uri text,mode text,status int);
create function extensions.http_header(field varchar,value varchar) returns extensions.http_header language sql immutable as $$select row(field,value)::extensions.http_header$$;
create function extensions.http_set_curlopt(opt varchar,val varchar) returns boolean language sql as $$select opt in ('CURLOPT_TIMEOUT_MS','CURLOPT_CONNECTTIMEOUT','CURLOPT_SSL_VERIFYHOST','CURLOPT_SSL_VERIFYPEER')$$;
create function extensions.http_reset_curlopt() returns boolean language sql as $$select true$$;
create function extensions.http(request extensions.http_request) returns extensions.http_response language plpgsql set search_path='' as $$
declare nonce text;mode text;reply jsonb;status_code int;
begin
 if request.method<>'HEAD' or request.uri<>'https://ueyiqauadzsghsvwchhj.supabase.co/functions/v1/chat-push-v1' or request.content is not null then raise exception 'Unexpected fixture request';end if;
 select h.value into nonce from unnest(request.headers) h where h.field='X-Sakura-Worker-Nonce';
 reply:=public.take_chat_push_worker_v1(nonce);mode:=reply->>'mode';status_code:=case when reply is null then 401 else 200 end;
 insert into private.fixture_http_calls values(request.method,request.uri,mode,status_code);
 return row(status_code,null,null,null)::extensions.http_response;
end $$;
revoke all on function extensions.http(extensions.http_request),extensions.http_set_curlopt(varchar,varchar),extensions.http_reset_curlopt() from public,anon,authenticated,service_role;
