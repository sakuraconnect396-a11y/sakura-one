"""Disposable native PG: held issuer transaction must not block worker consumption.
Requires pg Node client and a local loopback-only TCP listener; no real network or secrets."""
import sys,tempfile,subprocess,os
from pathlib import Path
import chat_push_http_native_v1 as H
import ranking_native_cutover_v1 as R
ROOT=Path(__file__).resolve().parents[1]
def main():
 with tempfile.TemporaryDirectory(prefix='push-http-concurrency-') as d:
  p=Path(d);pgbin=Path(sys.argv[1]);c=R.Cluster(pgbin,p/'db')
  H.baseline(c);c.execute((ROOT/'drafts/chat_push_devices_v1.sql').read_text());c.execute((ROOT/'drafts/chat_push_worker_http_v1.sql').read_text())
  c.execute("select private.chat_push_init_http_auth_v1()")
  server=subprocess.run([str(pgbin/'pg_ctl'),'-D',str(c.path),'-l',str(p/'server.log'),'-o',"-k '' -h 127.0.0.1 -p 55431",'-w','start'],capture_output=True,text=True)
  if server.returncode:raise RuntimeError('Native loopback unavailable; concurrent test not performed: '+(p/'server.log').read_text()[-600:])
  try:
   env=dict(os.environ,PG_TEST_SOCKET='127.0.0.1',PG_NODE_CLIENT=sys.argv[2])
   subprocess.run(['node',str(ROOT/'tests/chat_push_http_concurrency_v1.cjs')],env=env,check=True)
  finally:subprocess.run([str(pgbin/'pg_ctl'),'-D',str(c.path),'-m','fast','-w','stop'],stdout=subprocess.DEVNULL)
if __name__=='__main__':main()
