-- Alternative scheduler; install only after verified fresh http extension
-- and exact function ACL. No persistent HTTP queue and no held row lock.
begin;
create function private.chat_push_schedule_http_v1(p_probe boolean default false) returns integer
language plpgsql security definer set search_path='' as $$
declare ctl private.chat_push_worker_control_v1%rowtype;nonce text;key_payload jsonb;key_segment text;status_code int;
begin
 select * into ctl from private.chat_push_worker_control_v1 where singleton;
 if ctl.gateway_anon_jwt is null then return null;end if;
 begin
  key_segment:=translate(split_part(ctl.gateway_anon_jwt,'.',2),'-_','+/');
  key_payload:=convert_from(decode(key_segment||repeat('=',(4-length(key_segment)%4)%4),'base64'),'UTF8')::jsonb;
 exception when others then return null;end;
 if key_payload->>'role' is distinct from 'anon' or key_payload->>'ref' is distinct from 'ueyiqauadzsghsvwchhj' then return null;end if;
 nonce:=private.chat_push_issue_http_v1(p_probe);
 if nonce is null then return null;end if;
 -- Dedicated cron session; do not reset CURL state in unrelated sessions.
 -- No browser role is granted this fixed endpoint RPC. Use only the public
 -- anon gateway JWT and minute-bound nonce, never a service/Vault secret.
 begin
  perform extensions.http_reset_curlopt();
  if not extensions.http_set_curlopt('CURLOPT_TIMEOUT_MS','50000') then return null;end if;
  if not extensions.http_set_curlopt('CURLOPT_CONNECTTIMEOUT','5') then
   perform extensions.http_reset_curlopt();return null;end if;
  if not extensions.http_set_curlopt('CURLOPT_SSL_VERIFYHOST','2') or not extensions.http_set_curlopt('CURLOPT_SSL_VERIFYPEER','1') then
   perform extensions.http_reset_curlopt();return null;end if;
  -- pgsql-http 1.6 follows redirects for non-HEAD methods, but explicitly
  -- excludes HEAD. HEAD with one-time signed header keeps worker traffic
  -- fixed to the exact project endpoint and returns status only.
  select r.status into status_code from extensions.http((
    'HEAD','https://ueyiqauadzsghsvwchhj.supabase.co/functions/v1/chat-push-v1',
    array[extensions.http_header('Authorization','Bearer '||ctl.gateway_anon_jwt),
          extensions.http_header('X-Sakura-Worker-Nonce',nonce)],
    null,null)::extensions.http_request) r;
  perform extensions.http_reset_curlopt();
 exception when others then
  perform extensions.http_reset_curlopt();return null;
 end;
 if status_code between 100 and 599 then
  update private.chat_push_worker_runs_v1 set http_status=status_code where token_hash=extensions.digest(nonce,'sha256') and consumed_at is not null;
  return status_code;
 end if;
 return null;
end $$;
revoke all on function private.chat_push_schedule_http_v1(boolean) from public,anon,authenticated,service_role;
commit;
