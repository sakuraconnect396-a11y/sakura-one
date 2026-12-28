"""Independent native PG17 historical records candidate replay, no live data."""
import sys,tempfile,json,subprocess,os
from pathlib import Path
import chat_push_native_v1 as P
import ranking_native_cutover_v1 as R
ROOT=Path(__file__).resolve().parents[1]
CAT=(ROOT/'scripts/historical_records_release_catalog_v1.sql').read_text().strip().removesuffix(';')
def main():
 R.SQL=CAT
 protected='--legacy-protected' in sys.argv
 args=[a for a in sys.argv[1:] if a not in ('--legacy-protected','--rpc-only')]
 if not 1<=len(args)<=2:raise SystemExit('usage: script <native bin> [node pg path] [--legacy-protected] [--rpc-only]')
 with tempfile.TemporaryDirectory(prefix='historical-native-') as d:
  p=Path(d);r=R.Cluster(Path(args[0]),p/'ref');c=R.Cluster(Path(args[0]),p/'trial')
  if len(args)>1:r.prime_normal_oids();c.prime_normal_oids()
  P.baseline(r);P.baseline(c)
  for cluster in (r,c):cluster.execute((ROOT/'tests/fixtures/historical_beta_legacy_rpc_v1.sql').read_text())
  if protected:
   for cluster in (r,c):cluster.execute((ROOT/'drafts/legacy_rankings_guarded_beta_20261224.sql').read_text())
  before=r.snapshot(p/'before.json');assert c.snapshot(p/'trial-before.json')==before
  b=r.digest(p/'before.digest').replace('\t',':');print('before',b,flush=True)
  assert b==('157:03261ac8b8e00b64371256f7da321461' if protected else '157:f864e6e33ff1e6876955ddb75bc4bdf1'),b
  r.execute("set local search_path=pg_catalog,public; copy (select jsonb_object_agg(component,md5(contract::text)) from ("+CAT+") s) to '"+str(p/'component-digests.json')+"';")
  if not protected:r.execute((ROOT/'drafts/protect_historical_competition_rankings.sql').read_text())
  r.execute((ROOT/'drafts/historical_team_records_v1.sql').read_text())
  after=r.snapshot(p/'after.json');a=r.digest(p/'after.digest').replace('\t',':');print('after',a,flush=True)
  assert a=='211:6aefbe5db0697388c89fe101129a28f6',a
  def guard(phase,expected):
   return f"""do $history_guard$ begin
 if (select count(*)::text||':'||md5(string_agg(component||':'||md5(contract::text),E'\\n' order by component collate "C")) from ({CAT}) s) is distinct from '{expected}' then raise exception 'Historical catalog mismatch: {phase}';end if;
end $history_guard$;\n"""
  sql="begin;\nset local search_path=pg_catalog,public;\nset local lock_timeout='5s';\nset local statement_timeout='60s';\nlock table public.teams,public.team_members,public.athletes,public.parent_links,public.competition_records in share row exclusive mode;\n"+guard('before',b)+('' if protected else R.body((ROOT/'drafts/protect_historical_competition_rankings.sql').read_text()))+R.body((ROOT/'drafts/historical_team_records_v1.sql').read_text())+guard('after',a)+"commit;\n"
  c.execute("grant execute on function public.get_team_rankings(uuid,boolean) to anon")
  c.execute(sql,'Historical catalog mismatch: before')
  c.execute("revoke execute on function public.get_team_rankings(uuid,boolean) from anon")
  assert c.snapshot(p/'before-rollback.json')==before
  pos=sql.rindex('do $history_guard$ begin')
  c.execute(sql[:pos]+"grant execute on function public.historical_record_setting_v1(uuid,boolean) to anon;\n"+sql[pos:],'Historical catalog mismatch: after')
  assert c.snapshot(p/'after-rollback.json')==before
  c.execute(sql);assert c.snapshot(p/'trial-after.json')==after
  print('PASS independent native before/after and drift rollback (no release authorization)',flush=True)
  if len(args)>1:
   pg_bin=Path(args[0]);server=subprocess.run([str(pg_bin/'pg_ctl'),'-D',str(c.path),'-l',str(p/'server.log'),'-o',"-k '' -h 127.0.0.1 -p 55433",'-w','start'],capture_output=True,text=True)
   if server.returncode:raise RuntimeError('Native loopback unavailable: '+(p/'server.log').read_text()[-600:])
   try:subprocess.run(['node',str(ROOT/'tests/historical_records_native_access_v1.cjs')]+(['--rpc-only'] if '--rpc-only' in sys.argv else []),env=dict(os.environ,PG_NODE_CLIENT=args[1]),check=True)
   finally:subprocess.run([str(pg_bin/'pg_ctl'),'-D',str(c.path),'-m','fast','-w','stop'],stdout=subprocess.DEVNULL)
  Path('/tmp/historical-guard-candidate-after-legacy.sql' if protected else '/tmp/historical-guard-candidate.sql').write_text(sql)
if __name__=='__main__':main()
