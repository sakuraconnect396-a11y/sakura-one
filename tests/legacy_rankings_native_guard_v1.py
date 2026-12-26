"""Native independent before/after, separate legacy-only change. No live DB."""
import sys,tempfile
from pathlib import Path
import chat_push_native_v1 as P
import ranking_native_cutover_v1 as R
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from generate_legacy_rankings_guard_v1 import CAT,BEFORE,AFTER,candidate
def main():
 R.SQL=CAT
 with tempfile.TemporaryDirectory(prefix='legacy-rank-native-') as d:
  p=Path(d);r=R.Cluster(Path(sys.argv[1]),p/'reference');c=R.Cluster(Path(sys.argv[1]),p/'trial')
  for cluster in (r,c):
   P.baseline(cluster);cluster.execute((ROOT/'tests/fixtures/historical_beta_legacy_rpc_v1.sql').read_text())
  before=r.snapshot(p/'before.json');assert c.snapshot(p/'trial-before.json')==before
  b=r.digest(p/'before.digest').replace('\t',':');assert b==BEFORE;print('before',b,flush=True)
  r.execute((ROOT/'drafts/protect_historical_competition_rankings.sql').read_text())
  after=r.snapshot(p/'after.json');a=r.digest(p/'after.digest').replace('\t',':');print('after',a,flush=True);assert a==AFTER
  changes=[u['component'] for u,v in zip(before,after) if u!=v]
  assert changes==['function:public.get_team_rankings(uuid, boolean)'],changes
  sql=candidate(a)
  c.execute("grant execute on function public.get_team_rankings(uuid,boolean) to anon")
  c.execute(sql,'Legacy ranking catalog mismatch: before')
  c.execute("revoke execute on function public.get_team_rankings(uuid,boolean) from anon")
  assert c.snapshot(p/'before-rollback.json')==before
  pos=sql.rindex('do $legacy_rank_guard$ begin')
  c.execute(sql[:pos]+"grant execute on function public.get_team_rankings(uuid,boolean) to anon;\n"+sql[pos:],'Legacy ranking catalog mismatch: after')
  assert c.snapshot(p/'after-rollback.json')==before
  c.execute(sql);assert c.snapshot(p/'trial-after.json')==after
  # Preserve data and all current ranking settings by construction:
  # only one function definition changed and no application rows mutated.
  assert (ROOT/'drafts/legacy_rankings_guarded_beta_20261224.sql').read_text()==sql
  print('PASS legacy-only guarded native changes exactly one function, both drift rollbacks, synthetic actor denial',flush=True)
if __name__=='__main__':main()
