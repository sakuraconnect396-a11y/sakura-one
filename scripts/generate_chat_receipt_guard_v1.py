"""Add the missing receipt and strengthen the operator-only switch.
No live writes, no team cutover. Reviewed beta118 exact schema only."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
CAT=(ROOT/'scripts/chat_release_catalog_v1.sql').read_text().strip().removesuffix(';')
BEFORE='199:5778b378c3cdc704c56d818e19e1144e'
AFTER='200:68339515d7cef68f72ea260d74b7a312'
def guard(phase,expected):
 return f"""do $chat_guard$ begin
 if (select count(*)::text||':'||md5(string_agg(component||':'||md5(contract::text),E'\\n' order by component collate "C")) from ({CAT}) s) is distinct from '{expected}' then raise exception 'Chat receipt catalog mismatch: {phase}';end if;
end $chat_guard$;
"""
def make(sentinel=True):
 scoped=(ROOT/'drafts/chat_scoped_dispatch_v1.sql').read_text()
 receipt=scoped[scoped.index('-- Exact, read-only acknowledgement.'):scoped.index('revoke all on function private.chat_dispatch_target_v1')]
 cutover=(ROOT/'drafts/chat_legacy_cutover_state_v1.sql').read_text()
 setter=cutover[cutover.index('create function private.set_legacy_chat_readonly_v1'):cutover.index('revoke all on function private.assert_legacy_chat_writable_v1')].replace('create function','create or replace function',1)
 s="""-- Beta only, no actual messages or cutover rows modified.
begin;
set local search_path=pg_catalog,public;
set local standard_conforming_strings=on;
set local lock_timeout='5s';
set local statement_timeout='60s';
lock table public.teams,public.team_members,public.athletes,public.parent_links,public.athlete_locations,public.team_locations,private.chat_dispatch_v1,private.chat_dispatch_recipients_v1,private.team_messages_052,private.legacy_chat_readonly_v1 in share row exclusive mode;
"""+guard('before',BEFORE)+receipt+setter+guard('after',AFTER)
 if sentinel:
  s+="""
do $chat_no_actor$ begin
 if exists(select from public.team_members where user_id='00000000-0000-0000-0000-000000000000'::uuid) then raise exception 'Synthetic actor collision';end if;
end $chat_no_actor$;
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000000',true);
select set_config('request.jwt.claims','{"sub":"00000000-0000-0000-0000-000000000000","role":"authenticated"}',true);
do $chat_auth$ declare t uuid:='00000000-0000-0000-0000-000000000000';begin
 if current_user<>'authenticated' or auth.uid() is distinct from t then raise exception 'Unexpected chat actor';end if;
 if not row_security_active('private.chat_dispatch_v1'::regclass) or not row_security_active('private.chat_dispatch_recipients_v1'::regclass) or not row_security_active('private.team_messages_052'::regclass) then raise exception 'Chat RLS inactive';end if;
 if exists(select from public.list_chat_dispatch_v1(t,null,null)) then raise exception 'Nonmember inbox exposed';end if;
 begin perform public.get_chat_dispatch_receipt_v1(t,t);raise exception 'Nonmember receipt accepted';exception when insufficient_privilege then null;end;
 begin perform public.preview_chat_dispatch_v1(t,'broadcast',null);raise exception 'Nonmember preview accepted';exception when insufficient_privilege then null;end;
 begin perform public.list_legacy_team_chat_v1(t,null,null);raise exception 'Nonmember archive accepted';exception when insufficient_privilege then null;end;
 if has_function_privilege(current_user,'private.set_legacy_chat_readonly_v1(uuid,boolean)','execute') then raise exception 'Browser cutover permission';end if;
end $chat_auth$;
reset role;
set local role anon;
select set_config('request.jwt.claim.sub','',true);
select set_config('request.jwt.claims','{"role":"anon"}',true);
do $chat_anon$ declare t uuid:='00000000-0000-0000-0000-000000000000';begin
 if current_user<>'anon' or auth.uid() is not null then raise exception 'Unexpected anonymous actor';end if;
 begin perform public.get_chat_dispatch_receipt_v1(t,t);raise exception 'Anonymous receipt accepted';exception when insufficient_privilege then null;end;
 begin perform public.list_chat_dispatch_v1(t,null,null);raise exception 'Anonymous inbox accepted';exception when insufficient_privilege then null;end;
 begin perform public.list_legacy_team_chat_v1(t,null,null);raise exception 'Anonymous archive accepted';exception when insufficient_privilege then null;end;
end $chat_anon$;
reset role;
"""
 return s+'commit;\n'
if __name__=='__main__': Path(sys.argv[1]).write_text(make())
