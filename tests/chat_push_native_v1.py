"""Native catalog vs live, independent replay and rollback (single user DDL only)."""
import sys,tempfile
from pathlib import Path
import chat_native_beta118_v1 as N
import ranking_native_cutover_v1 as R
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from generate_chat_push_guard_v1 import make,CAT
R.SQL=CAT
def baseline(c):
 N.baseline(c);c.execute((ROOT/'drafts/chat_unread_v1.sql').read_text());c.execute((ROOT/'tests/fixtures/chat_push_beta123_platform_v1.sql').read_text())
def main():
 with tempfile.TemporaryDirectory(prefix='chat-push-native-') as d:
  p=Path(d);r=R.Cluster(Path(sys.argv[1]),p/'ref');c=R.Cluster(Path(sys.argv[1]),p/'trial')
  baseline(r);baseline(c)
  before=r.snapshot(p/'before.json');assert c.snapshot(p/'trial-before.json')==before
  b=r.digest(p/'before.digest').replace('\t',':');print('before',b,flush=True)
  Path('/tmp/chat-push-native-before.json').write_text((p/'before.json').read_text())
  r.execute((ROOT/'drafts/chat_push_devices_v1.sql').read_text());after=r.snapshot(p/'after.json')
  a=r.digest(p/'after.digest').replace('\t',':');print('after',a,flush=True)
  sql=make(b,a,False)
  c.execute("grant execute on function public.list_chat_dispatch_v1(uuid,timestamptz,uuid) to anon")
  c.execute(sql,"Chat push catalog mismatch: before")
  c.execute("revoke execute on function public.list_chat_dispatch_v1(uuid,timestamptz,uuid) from anon")
  assert c.snapshot(p/'before-rollback.json')==before
  pos=sql.rindex('do $push_guard$ begin')
  c.execute(sql[:pos]+"grant execute on function public.claim_chat_push_v1(integer) to anon;\n"+sql[pos:],"Chat push catalog mismatch: after")
  assert c.snapshot(p/'after-rollback.json')==before
  c.execute(sql);assert c.snapshot(p/'trial-after.json')==after
  (ROOT/'drafts/chat_push_guarded_beta_20261224.sql').write_text(make(b,a))
  print('PASS independent before/after and rollback guards')
if __name__=='__main__':main()
