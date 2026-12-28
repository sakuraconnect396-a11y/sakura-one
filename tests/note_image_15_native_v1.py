import sys,tempfile
from pathlib import Path
import note_image_native_beta116_v1 as N
import ranking_native_cutover_v1 as R
import fee_native_beta112_v1 as F
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from generate_note_image_15_v1 import functions,make
def baseline(c):
 N.baseline(c);F.draft(c,'team_note_images_v1');F.draft(c,'note_image_edge_v1')
 c.execute('update private.note_image_edge_gate_v1 set enabled=true where singleton;')
def main():
 with tempfile.TemporaryDirectory(prefix='native-image-15-') as d:
  p=Path(d);r=R.Cluster(Path(sys.argv[1]),p/'ref');c=R.Cluster(Path(sys.argv[1]),p/'trial')
  for x in (r,c):baseline(x)
  before=r.snapshot(p/'before.json');assert c.snapshot(p/'trial-before.json')==before
  assert r.digest(p/'before.digest')=='194\t0b486c9f0008e081d9f9a56f2790fec0'
  r.execute(functions());after=r.snapshot(p/'after.json');digest=r.digest(p/'after.digest')
  print('after',digest,flush=True);n,h=digest.split('\t');assert n=='194'
  sql=make(h,False)
  c.execute("create policy deliberately_broad on storage.objects for select to authenticated using(true)")
  c.execute(sql,"Note image catalog mismatch: before")
  c.execute("drop policy deliberately_broad on storage.objects")
  assert c.snapshot(p/'before-rollback.json')==before
  pos=sql.rindex('do $image_guard$ begin')
  c.execute(sql[:pos]+"grant execute on function public.note_image_edge_rate_v1(uuid,text) to anon;\n"+sql[pos:],"Note image catalog mismatch: after")
  assert c.snapshot(p/'after-rollback.json')==before
  c.execute(sql);assert c.snapshot(p/'trial-after.json')==after
  print('PASS exact 194 components / both drift rollbacks / independent native successor')
  (ROOT/'drafts/note_image_15_guarded_beta_20261224.sql').write_text(make(h))
if __name__=='__main__':main()
