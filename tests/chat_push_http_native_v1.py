"""Independent full app replay with reduced Vault contract, no real secrets."""
import sys,tempfile
from pathlib import Path
import chat_push_native_v1 as P
import ranking_native_cutover_v1 as R
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from generate_chat_push_http_guard_v1 import make,CAT
R.SQL=CAT
def baseline(c):
 P.baseline(c);c.execute((ROOT/'tests/fixtures/chat_push_worker_platform_v1.sql').read_text());c.execute((ROOT/'tests/fixtures/chat_push_http_platform_v1.sql').read_text())
 c.execute("""grant usage on schema vault to supabase_admin; alter table vault.secrets owner to supabase_admin;
 alter view vault.decrypted_secrets owner to supabase_admin;
 alter function vault.create_secret(text,text,text,uuid) owner to supabase_admin;
 grant all on vault.secrets,vault.decrypted_secrets to postgres,service_role;
 grant execute on function vault.create_secret(text,text,text,uuid) to postgres,service_role;""")
def main():
 with tempfile.TemporaryDirectory(prefix='chat-push-http-native-') as d:
  p=Path(d);r=R.Cluster(Path(sys.argv[1]),p/'ref');c=R.Cluster(Path(sys.argv[1]),p/'trial')
  baseline(r);baseline(c)
  before=r.snapshot(p/'before.json');assert c.snapshot(p/'trial-before.json')==before
  b=r.digest(p/'before.digest').replace('\t',':');print('before',b,flush=True)
  Path('/tmp/chat-push-http-native-before.json').write_text((p/'before.json').read_text())
  r.execute((ROOT/'drafts/chat_push_devices_v1.sql').read_text())
  r.execute((ROOT/'drafts/chat_push_worker_http_v1.sql').read_text());r.execute((ROOT/'drafts/chat_push_scheduler_http_v1.sql').read_text());after=r.snapshot(p/'after.json')
  a=r.digest(p/'after.digest').replace('\t',':');print('after',a,flush=True)
  sql=make(b,a,False,False)
  c.execute("grant execute on function public.list_chat_dispatch_v1(uuid,timestamptz,uuid) to anon")
  c.execute(sql,"Chat push HTTP catalog mismatch: before")
  c.execute("revoke execute on function public.list_chat_dispatch_v1(uuid,timestamptz,uuid) from anon")
  assert c.snapshot(p/'before-rollback.json')==before
  pos=sql.rindex('do $push_worker_guard$ begin')
  c.execute(sql[:pos]+"grant execute on function public.take_chat_push_worker_v1(text) to anon;\n"+sql[pos:],"Chat push HTTP catalog mismatch: after")
  assert c.snapshot(p/'after-rollback.json')==before
  c.execute(sql);assert c.snapshot(p/'trial-after.json')==after
  (ROOT/'drafts/chat_push_http_guarded_beta_20261224.sql').write_text(make(b,a))
  print('PASS combined independent before/after and rollback guards')
if __name__=='__main__':main()
