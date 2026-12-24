-- Candidate, do not run until both actual pg_net/cron catalogs and ACLs
-- are independently verified. No extension install or job creation here.
begin;
create function private.chat_push_schedule_v1(p_probe boolean default false) returns boolean
language plpgsql security definer set search_path='' as $$
declare ctl private.chat_push_worker_control_v1%rowtype;nonce text;request_id bigint;key_payload jsonb;key_segment text;
begin
 -- Do not enqueue even a short-lived nonce if browser roles can read
 -- the queue at table OR column level. No credentials in job definition.
 if to_regclass('net.http_request_queue') is null
 or exists(select from (values('anon'),('authenticated'),('service_role')) r(role_name)
 where has_table_privilege(role_name,'net.http_request_queue','SELECT')
 or has_any_column_privilege(role_name,'net.http_request_queue','SELECT'))
 then return false;end if;
 select * into ctl from private.chat_push_worker_control_v1 where singleton for update;
 if ctl.gateway_anon_jwt is null then return false;end if;
 -- This must be the PUBLIC anon JWT, never a service_role JWT. The
 -- platform gateway verifies signature and the nonce separately.
 begin
  key_segment:=translate(split_part(ctl.gateway_anon_jwt,'.',2),'-_','+/');
  key_payload:=convert_from(decode(key_segment||repeat('=',(4-length(key_segment)%4)%4),'base64'),'UTF8')::jsonb;
 exception when others then return false;end;
 if key_payload->>'role' is distinct from 'anon' or key_payload->>'ref' is distinct from 'ueyiqauadzsghsvwchhj' then return false;end if;
 nonce:=private.chat_push_issue_worker_v1(p_probe);
 if nonce is null then return false;end if;
 request_id:=net.http_post(url:='https://ueyiqauadzsghsvwchhj.supabase.co/functions/v1/chat-push-v1',
  body:=jsonb_build_object('nonce',nonce),headers:=jsonb_build_object('Content-Type','application/json',
  'Authorization','Bearer '||ctl.gateway_anon_jwt),timeout_milliseconds:=50000);
 if request_id is null then raise exception 'Push scheduler queue unavailable';end if;
 update private.chat_push_worker_runs_v1 set net_request_id=request_id where token_hash=extensions.digest(nonce,'sha256');
 return true;
end $$;
revoke all on function private.chat_push_schedule_v1(boolean) from public,anon,authenticated,service_role;
commit;
-- Only once after independent catalog/negative/empty probe verification,
-- use operator-owned cron.schedule('sakura_chat_push_v1','* * * * *',
-- $$select private.chat_push_schedule_v1(false)$$). No key in cron.job.
