"""Guard exact live beta121 chat catalog; no real app rows are inserted or edited."""
from pathlib import Path
import re,sys
from generate_chat_receipt_guard_v1 import guard
ROOT=Path(__file__).resolve().parent.parent
BEFORE='200:68339515d7cef68f72ea260d74b7a312'
def make(after,sentinel=True):
 body=re.sub(r'(?im)^\s*(begin|commit);\s*$','',(ROOT/'drafts/chat_unread_v1.sql').read_text())
 s="""begin;
set local search_path=pg_catalog,public;
set local lock_timeout='5s';
set local statement_timeout='60s';
lock table public.teams,public.team_members,public.athletes,public.parent_links,public.athlete_locations,public.team_locations,private.chat_dispatch_v1,private.chat_dispatch_recipients_v1,private.team_messages_052,private.legacy_chat_readonly_v1 in share row exclusive mode;
"""+guard('before',BEFORE)+body+'\n'+guard('after',after)
 if sentinel:s+="""
do $no_actor$ begin
 if exists(select from public.team_members where user_id='00000000-0000-0000-0000-000000000000'::uuid) then raise exception 'Synthetic actor collision';end if;
end $no_actor$;
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000000',true);
select set_config('request.jwt.claims','{"sub":"00000000-0000-0000-0000-000000000000","role":"authenticated"}',true);
do $probe$ declare z uuid:='00000000-0000-0000-0000-000000000000';begin
 if auth.uid() is distinct from z or current_user<>'authenticated' or not row_security_active('private.chat_dispatch_recipients_v1'::regclass) then raise exception 'Unexpected actor or RLS inactive';end if;
 if public.get_chat_unread_total_v1()<>0 then raise exception 'Nonmember count exposed';end if;
 begin perform public.get_chat_unread_v1(z,array[z]);raise exception 'Nonmember unread accepted';exception when insufficient_privilege then null;end;
 begin perform public.mark_chat_read_v1(z,array[z]);raise exception 'Nonmember write accepted';exception when insufficient_privilege then null;end;
 if has_function_privilege(current_user,'private.chat_visible_incoming_v1(uuid,uuid[])','execute') or has_column_privilege(current_user,'private.chat_dispatch_recipients_v1','read_at','UPDATE') then raise exception 'Private read access exposed';end if;
end $probe$;
reset role;
set local role anon;
select set_config('request.jwt.claim.sub','',true);
select set_config('request.jwt.claims','{"role":"anon"}',true);
do $anon$ declare z uuid:='00000000-0000-0000-0000-000000000000';begin
 begin perform public.get_chat_unread_total_v1();raise exception 'Anon count accepted';exception when insufficient_privilege then null;end;
 begin perform public.get_chat_unread_v1(z,array[z]);raise exception 'Anon read accepted';exception when insufficient_privilege then null;end;
 begin perform public.mark_chat_read_v1(z,array[z]);raise exception 'Anon write accepted';exception when insufficient_privilege then null;end;
end $anon$;
reset role;
"""
 return s+'commit;\n'
if __name__=='__main__':Path(sys.argv[2]).write_text(make(sys.argv[1]))
