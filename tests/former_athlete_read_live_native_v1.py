"""Read API independent native exact-catalog plan. All DBs disposable."""
from pathlib import Path
import sys,tempfile
import ranking_native_cutover_v1 as R
import chat_push_native_v1 as P
ROOT=Path(__file__).resolve().parents[1];CAT=(ROOT/'scripts/former_athlete_read_release_catalog_v1.sql').read_text().strip().removesuffix(';');R.SQL=CAT
def guard(phase,value):
 return """do $former_guard$ begin
 if (select count(*)::text||':'||md5(string_agg(component||':'||md5(contract::text),E'\\n' order by component collate "C")) from ("""+CAT+""") s) is distinct from '"""+value+"""' then raise exception 'Former read catalog mismatch: """+phase+"""';end if;
end $former_guard$;\n"""
def run():
 with tempfile.TemporaryDirectory(prefix='former-read-') as d:
  p=Path(d);r=R.Cluster(Path(sys.argv[1]),p/'ref');c=R.Cluster(Path(sys.argv[1]),p/'trial')
  for cluster in (r,c):
   P.baseline(cluster)
   for f in ('tests/fixtures/historical_beta_legacy_rpc_v1.sql','drafts/protect_historical_competition_rankings.sql','drafts/historical_team_records_v1.sql','drafts/historical_default_open_v1.sql'):cluster.execute((ROOT/f).read_text())
   # Actual metadata confirms explicit service_role grants on these three existing RPCs.
   cluster.execute('grant execute on function public.accept_invite(uuid),public.create_invite(uuid,uuid,text),public.revoke_invite(uuid) to service_role;')
  before=r.snapshot(p/'ref-before.json');assert c.snapshot(p/'trial-before.json')==before
  b=r.digest(p/'before.digest').replace('\t',':');print('before',b,flush=True)
  r.execute("set local search_path=pg_catalog,public; copy (select encode(convert_to(jsonb_object_agg(component,md5(contract::text))::text,'UTF8'),'hex') from ("+CAT+") s) to '/tmp/former-read-native-before.hex';")
  # Only exact live-catalog equality admits a release candidate.
  assert b=='286:3e35648db7856f61fd7057d6515d13bd',b
  body=(ROOT/'drafts/former_athlete_read_live_v1.sql').read_text();r.execute(body)
  after=r.snapshot(p/'ref-after.json');a=r.digest(p/'after.digest').replace('\t',':');print('after',a,flush=True)
  bm={x['component']:x['contract'] for x in before};am={x['component']:x['contract'] for x in after}
  assert all(am[k]==v for k,v in bm.items()) and len(am)-len(bm)==4
  sql="begin;\nset local search_path=pg_catalog,public;set local lock_timeout='5s';set local statement_timeout='60s';\n"+guard('before',b)+body+guard('after',a)+"commit;\n"
  c.execute('grant execute on function public.get_team_rankings(uuid,boolean) to anon')
  c.execute(sql,'Former read catalog mismatch: before')
  c.execute('revoke execute on function public.get_team_rankings(uuid,boolean) from anon')
  assert c.snapshot(p/'before-rollback.json')==before
  pos=sql.rindex('do $former_guard$')
  c.execute(sql[:pos]+"grant execute on function public.former_athlete_archive_v1(text,uuid,uuid,date,uuid) to anon;\n"+sql[pos:],'Former read catalog mismatch: after')
  assert c.snapshot(p/'after-rollback.json')==before
  c.execute(sql);assert c.snapshot(p/'trial-after.json')==after
  print('PASS exact before/after and drift rollback; only four read functions added')
  (ROOT/'drafts/former_athlete_read_guarded_beta_20261224.sql').write_text(sql)
if __name__=='__main__':run()
