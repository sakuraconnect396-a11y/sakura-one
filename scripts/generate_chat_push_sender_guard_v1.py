"""Provider-independent sender-triggered beta-only OFF migration candidate."""
from pathlib import Path
import re,sys
ROOT=Path(__file__).resolve().parents[1]
CAT=(ROOT/'scripts/chat_push_sender_release_catalog_v1.sql').read_text().strip().removesuffix(';')
def guard(phase,expected):
 return f"""do $sender_guard$ begin
 if (select count(*)::text||':'||md5(string_agg(component||':'||md5(contract::text),E'\\n' order by component collate "C")) from ({CAT}) s) is distinct from '{expected}' then raise exception 'Chat push sender catalog mismatch: {phase}';end if;
end $sender_guard$;
"""
def body(name):
 return re.sub(r'(?im)^\s*(begin|commit);\s*$','',(ROOT/'drafts'/name).read_text())
def make(before,after,sentinel=True):
 s="""-- Initial OFF. Beta only. No real subscriptions, keys, scheduler or external network.
begin;
set local search_path=pg_catalog,public;
set local lock_timeout='5s';
set local statement_timeout='60s';
lock table public.teams,public.team_members,public.athletes,public.parent_links,public.athlete_locations,public.team_locations,private.chat_dispatch_v1,private.chat_dispatch_recipients_v1,private.team_messages_052,private.legacy_chat_readonly_v1 in share row exclusive mode;
"""+guard('before',before)+body('chat_push_devices_v1.sql')+'\n'+body('chat_push_sender_wake_v1.sql')+'\n'+guard('after',after)
 if sentinel:s+="""
do $owner$ begin
 if (select count(*) from private.chat_push_config_v1 where not enabled and vapid_public_key is null)<>1
 or (select count(*) from private.chat_push_sender_control_v1 where not enabled and not bootstrap_requested and vault_key_id is null and bootstrap_ticket is null)<>1
 or exists(select from private.chat_push_devices_v1) or exists(select from private.chat_push_tickets_v1)
 or exists(select from private.chat_push_sender_runs_v1) then raise exception 'Unexpected push activation';end if;
 if exists(select from auth.sessions where id='00000000-0000-0000-0000-000000000000'::uuid or user_id='00000000-0000-0000-0000-000000000000'::uuid) then raise exception 'Synthetic actor collision';end if;
 if exists(select from vault.secrets where name='sakura_chat_push_v1_vapid') then raise exception 'Existing key collision';end if;
end $owner$;
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000000',true);
select set_config('request.jwt.claims','{"sub":"00000000-0000-0000-0000-000000000000","session_id":"00000000-0000-0000-0000-000000000000","role":"authenticated"}',true);
do $auth$ begin
 if current_user<>'authenticated' or not row_security_active('private.chat_push_devices_v1'::regclass) or not row_security_active('private.chat_push_tickets_v1'::regclass)
 or not row_security_active('private.chat_push_sender_control_v1'::regclass) or not row_security_active('private.chat_push_sender_runs_v1'::regclass) then raise exception 'Push RLS inactive';end if;
 begin perform public.chat_push_device_v1('status');raise exception 'Invalid session accepted';exception when insufficient_privilege then null;end;
 begin perform public.chat_push_sender_state_v1('00000000-0000-0000-0000-000000000000');raise exception 'Invalid sender state accepted';exception when insufficient_privilege then null;end;
 if has_table_privilege(current_user,'private.chat_push_devices_v1','select') or has_table_privilege(current_user,'private.chat_push_sender_runs_v1','select')
 or has_function_privilege(current_user,'public.begin_chat_push_sender_v1(uuid,uuid,uuid,uuid)','execute')
 or has_function_privilege(current_user,'public.claim_chat_push_sender_v1(uuid,integer)','execute')
 or has_function_privilege(current_user,'public.authorize_chat_push_sender_v1(uuid,uuid)','execute')
 or has_function_privilege(current_user,'public.begin_chat_push_sender_bootstrap_v1(uuid,uuid,uuid)','execute')
 or has_function_privilege(current_user,'public.finish_chat_push_sender_bootstrap_v1(uuid,uuid,uuid,uuid,text,text)','execute') then raise exception 'Private subscriptions or wake exposed';end if;
end $auth$;
reset role;
set local role anon;
do $anon$ begin
 begin perform public.chat_push_device_v1('status');raise exception 'Anon status accepted';exception when insufficient_privilege then null;end;
 begin perform public.chat_push_sender_state_v1('00000000-0000-0000-0000-000000000000');raise exception 'Anon sender state accepted';exception when insufficient_privilege then null;end;
 if has_function_privilege(current_user,'public.begin_chat_push_sender_v1(uuid,uuid,uuid,uuid)','execute')
 or has_function_privilege(current_user,'public.claim_chat_push_sender_v1(uuid,integer)','execute')
 or has_function_privilege(current_user,'public.authorize_chat_push_sender_v1(uuid,uuid)','execute')
 or has_function_privilege(current_user,'public.begin_chat_push_sender_bootstrap_v1(uuid,uuid,uuid)','execute')
 or has_function_privilege(current_user,'public.finish_chat_push_sender_bootstrap_v1(uuid,uuid,uuid,uuid,text,text)','execute') then raise exception 'Anonymous wake exposed';end if;
end $anon$;
reset role;
set local role service_role;
do $service$ declare z uuid:='00000000-0000-0000-0000-000000000000';begin
 if exists(select from public.claim_chat_push_v1(1)) or public.begin_chat_push_sender_v1(z,z,z,z) is not null
 or public.begin_chat_push_sender_bootstrap_v1(z,z,z) is not null or exists(select from public.claim_chat_push_sender_v1(z,1))
 or public.authorize_chat_push_sender_v1(z,z) is not null then raise exception 'Disabled worker returned data';end if;
 if has_table_privilege(current_user,'private.chat_push_devices_v1','select') or has_table_privilege(current_user,'private.chat_push_sender_runs_v1','select')
 or has_table_privilege(current_user,'private.chat_push_sender_control_v1','select') then raise exception 'Direct service access exposed';end if;
end $service$;
reset role;
"""
 return s+'commit;\n'
if __name__=='__main__':Path(sys.argv[3]).write_text(make(sys.argv[1],sys.argv[2]))
