"""Exact independent native chat schema before and after, two rollback checks."""
import sys,tempfile
from pathlib import Path
import chat_native_beta118_v1 as N
import ranking_native_cutover_v1 as R
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from generate_chat_unread_guard_v1 import make,BEFORE
def main():
 with tempfile.TemporaryDirectory(prefix='chat-unread-native-') as d:
  p=Path(d);r=R.Cluster(Path(sys.argv[1]),p/'ref');c=R.Cluster(Path(sys.argv[1]),p/'trial')
  N.baseline(r);N.baseline(c)
  before=r.snapshot(p/'before.json');assert c.snapshot(p/'trial-before.json')==before
  assert r.digest(p/'before.digest').replace('\t',':')==BEFORE
  r.execute((ROOT/'drafts/chat_unread_v1.sql').read_text());after=r.snapshot(p/'after.json')
  digest=r.digest(p/'after.digest').replace('\t',':');print('after',digest,flush=True)
  sql=make(digest,False)
  c.execute("grant execute on function public.list_chat_dispatch_v1(uuid,timestamptz,uuid) to anon")
  c.execute(sql,"Chat receipt catalog mismatch: before")
  c.execute("revoke execute on function public.list_chat_dispatch_v1(uuid,timestamptz,uuid) from anon")
  assert c.snapshot(p/'before-rollback.json')==before
  pos=sql.rindex('do $chat_guard$ begin')
  c.execute(sql[:pos]+"grant execute on function public.mark_chat_read_v1(uuid,uuid[]) to anon;\n"+sql[pos:],"Chat receipt catalog mismatch: after")
  assert c.snapshot(p/'after-rollback.json')==before
  c.execute(sql);assert c.snapshot(p/'trial-after.json')==after
  (ROOT/'drafts/chat_unread_guarded_beta_20261224.sql').write_text(make(digest))
  print('PASS exact independent before/after and both drift rollbacks')
if __name__=='__main__':main()
