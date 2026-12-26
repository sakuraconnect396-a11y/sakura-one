"""Independent native repository replay; compare the live metadata externally.
No live DB or real note. The native single-user path proves DDL, not RLS.
"""
import sys,tempfile,json
from pathlib import Path
import fee_native_beta112_v1 as F
import ranking_native_cutover_v1 as R
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from generate_note_audience_guard_v1 import make
R.SQL=(ROOT/'scripts/note_audience_release_catalog_v1.sql').read_text().strip().removesuffix(';')
def baseline(c):
 F.baseline(c)
 for n in F.STAGES:F.draft(c,n)
 F.draft(c,'team_notes_052')
 c.execute("grant all on public.team_notes_052 to service_role; grant execute on function public.bump_team_note_revision_052(),public.recheck_team_note_coach_052() to service_role;")
def main():
 with tempfile.TemporaryDirectory(prefix='native-note-audience-') as d:
  p=Path(d);r=R.Cluster(Path(sys.argv[1]),p/'ref');c=R.Cluster(Path(sys.argv[1]),p/'trial')
  baseline(r);baseline(c)
  before=r.snapshot(p/'before.json');assert c.snapshot(p/'trial-before.json')==before
  assert r.digest(p/'before.digest')=='101\t92eb6b99a87d8867b06afa3701ec6f98'
  F.draft(r,'team_note_audience_v1');after=r.snapshot(p/'after.json')
  assert r.digest(p/'after.digest')=='105\t44f069e7caae52c05f8a1cdf72e15415'
  sql=make(False)
  c.execute("grant select on public.team_notes_052 to anon")
  c.execute(sql,"Note audience catalog mismatch: before")
  c.execute("revoke select on public.team_notes_052 from anon")
  assert c.snapshot(p/'before-rollback.json')==before
  pos=sql.rindex('do $note_guard$ begin')
  c.execute(sql[:pos]+"grant execute on function public.team_note_audience_ready_v1() to anon;\n"+sql[pos:],"Note audience catalog mismatch: after")
  assert c.snapshot(p/'after-rollback.json')==before
  c.execute(sql);assert c.snapshot(p/'trial-after.json')==after
  print('PASS independently replayed native beta115 audience before/after and both drift rollbacks; native single-user not RLS')
if __name__=='__main__':main()
