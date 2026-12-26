"""Native reduced provider contract + full app schema, no live connection.
Single-user proves DDL/rollback only; PGlite and real sentinels separately prove RLS.
"""
import sys,tempfile
from pathlib import Path
import note_audience_native_beta115_v1 as N
import fee_native_beta112_v1 as F
import ranking_native_cutover_v1 as R
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from generate_note_image_guard_v1 import make
R.SQL=(ROOT/'scripts/note_image_release_catalog_v1.sql').read_text().strip().removesuffix(';')
def baseline(c):
 N.baseline(c);F.draft(c,'team_note_audience_v1')
 c.execute((ROOT/'tests/fixtures/note_image_beta116_platform_v1.sql').read_text())
def main():
 with tempfile.TemporaryDirectory(prefix='native-image-beta116-') as d:
  p=Path(d);r=R.Cluster(Path(sys.argv[1]),p/'ref');c=R.Cluster(Path(sys.argv[1]),p/'trial')
  baseline(r);baseline(c)
  before=r.snapshot(p/'before.json');assert c.snapshot(p/'trial-before.json')==before
  assert r.digest(p/'before.digest')=='121\t598d462c240bf13c9e101df9731d946b'
  F.draft(r,'team_note_images_v1');F.draft(r,'note_image_edge_v1');after=r.snapshot(p/'after.json')
  assert r.digest(p/'after.digest')=='194\t0b486c9f0008e081d9f9a56f2790fec0'
  sql=make(False)
  c.execute("create policy deliberately_broad on storage.objects for select to authenticated using(true)")
  c.execute(sql,"Note image catalog mismatch: before")
  c.execute("drop policy deliberately_broad on storage.objects")
  assert c.snapshot(p/'before-rollback.json')==before
  pos=sql.rindex('do $image_guard$ begin')
  c.execute(sql[:pos]+"grant execute on function public.note_image_edge_dispatch_v1(text,jsonb) to anon;\n"+sql[pos:],"Note image catalog mismatch: after")
  assert c.snapshot(p/'after-rollback.json')==before
  c.execute(sql);assert c.snapshot(p/'trial-after.json')==after
  print('PASS independent native beta116/image OFF catalogs and both drift rollbacks')
if __name__=='__main__':main()
