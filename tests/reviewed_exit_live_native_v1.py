"""New reviewed exit candidate, independent catalog and fictional TCP test."""
from pathlib import Path
import sys,tempfile,subprocess,os
import ranking_native_cutover_v1 as R
import chat_push_native_v1 as P
ROOT=Path(__file__).resolve().parents[1];CAT=(ROOT/'scripts/reviewed_exit_release_catalog_v1.sql').read_text().strip().removesuffix(';');R.SQL=CAT
def guard(phase,value):
 return """do $exit_guard$ begin
 if (select count(*)::text||':'||md5(string_agg(component||':'||md5(contract::text),E'\\n' order by component collate "C")) from ("""+CAT+""") s) is distinct from '"""+value+"""' then raise exception 'Reviewed exit catalog mismatch: """+phase+"""';end if;
end $exit_guard$;\n"""
def run():
 with tempfile.TemporaryDirectory(prefix='reviewed-exit-live-') as d:
  p=Path(d);r=R.Cluster(Path(sys.argv[1]),p/'ref');c=R.Cluster(Path(sys.argv[1]),p/'trial')
  for cluster in (r,c):
   cluster.prime_normal_oids();P.baseline(cluster)
   for f in ('tests/fixtures/historical_beta_legacy_rpc_v1.sql','drafts/protect_historical_competition_rankings.sql','drafts/historical_team_records_v1.sql','drafts/historical_default_open_v1.sql','drafts/former_athlete_read_live_v1.sql'):cluster.execute((ROOT/f).read_text())
   cluster.execute('grant execute on function public.accept_invite(uuid),public.create_invite(uuid,uuid,text),public.revoke_invite(uuid) to service_role;')
  before=r.snapshot(p/'ref-before.json');assert c.snapshot(p/'trial-before.json')==before
  b=r.digest(p/'before.digest').replace('\t',':');print('before',b,flush=True);assert b=='290:00aba520cee0f8f62b71d448d1a4353c',b
  draft=(ROOT/'drafts/reviewed_exit_live_v1.sql').read_text();r.execute(draft)
  after=r.snapshot(p/'ref-after.json');a=r.digest(p/'after.digest').replace('\t',':');print('after',a,flush=True)
  bm={x['component']:x['contract'] for x in before};am={x['component']:x['contract'] for x in after}
  changed={k for k,v in bm.items() if am.get(k)!=v};assert changed=={'function:public.accept_invite(uuid)'},changed
  sql="begin;\nset local search_path=pg_catalog,public;set local lock_timeout='5s';set local statement_timeout='60s';\nlock table public.athletes,public.parent_links,public.team_members,public.team_invites in share row exclusive mode;\n"+guard('before',b)+draft+guard('after',a)+"commit;\n"
  c.execute('grant execute on function public.accept_invite(uuid) to anon')
  c.execute(sql,'Reviewed exit catalog mismatch: before')
  c.execute('revoke execute on function public.accept_invite(uuid) from anon')
  assert c.snapshot(p/'before-rollback.json')==before
  pos=sql.rindex('do $exit_guard$')
  c.execute(sql[:pos]+"grant execute on function public.confirm_former_athlete_exit_ticket_v1(uuid) to anon;\n"+sql[pos:],'Reviewed exit catalog mismatch: after')
  assert c.snapshot(p/'after-rollback.json')==before
  c.execute(sql);assert c.snapshot(p/'trial-after.json')==after
  print('PASS exact before/after and drift rollback',flush=True)
  # Local fictional data only.
  c.execute((ROOT/'tests/recovery_existing_rows.sql').read_text())
  bin_dir=Path(sys.argv[1]);server=subprocess.run([str(bin_dir/'pg_ctl'),'-D',str(c.path),'-l',str(p/'server.log'),'-o',"-k '' -h 127.0.0.1 -p 55434",'-w','start'],capture_output=True,text=True)
  if server.returncode:raise RuntimeError((p/'server.log').read_text()[-600:])
  try:subprocess.run(['node',str(ROOT/'tests/reviewed_exit_live_native_v1.cjs')],env=dict(os.environ,PG_NODE_CLIENT=sys.argv[2]),check=True)
  finally:subprocess.run([str(bin_dir/'pg_ctl'),'-D',str(c.path),'-m','fast','-w','stop'],stdout=subprocess.DEVNULL)
  (ROOT/'drafts/reviewed_exit_guarded_beta_candidate.sql').write_text(sql)
if __name__=='__main__':run()
