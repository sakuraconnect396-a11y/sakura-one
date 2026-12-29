"""Rehearse album candidate against the repository replay of beta155.
No live credentials or data. Verify known exit catalog digest, strict RLS,
disabled gate, rollback and fictional Storage generations.
"""
import sys,tempfile,subprocess
from pathlib import Path
import beta155_scale_native as B
import ranking_native_cutover_v1 as R
ROOT=Path(__file__).resolve().parents[1]
bin_dir=Path(sys.argv[1]).resolve();port='55444'
with tempfile.TemporaryDirectory(prefix='album-photo-beta-native-') as d:
 p=Path(d);c=B.prepare(bin_dir,p)
 sys.path.insert(0,str(ROOT/'scripts'))
 from generate_note_image_15_v1 import functions
 c.execute('update private.note_image_edge_gate_v1 set enabled=true where singleton;'+functions())
 # Current provider column verified read-only: default DISABLED, non-null text.
 c.execute("alter table storage.buckets add column versioning_status text not null default 'DISABLED';")
 before=c.snapshot(p/'before.json')
 old_sql=R.SQL;R.SQL=(ROOT/'scripts/album_photo_dependency_catalog_v3.sql').read_text().strip()
 dep=c.digest(p/'dependency.digest').replace('\t',':');print('album dependency digest',dep,flush=True);assert dep=='43:fbb8b98d12e9d9db87035a6a8a0a3340',dep
 R.SQL=old_sql
 draft=(ROOT/'drafts/album_photo_beta_live_candidate_v3.sql').read_text()
 c.execute(draft,'Isolated fixture required')
 assert c.snapshot(p/'rollback.json')==before
 c.execute("set local sakura.isolated_beta_fixture='true';\n"+draft)
 assert c.snapshot(p/'after.json')==before,'unrelated exit catalog changed'
 R.SQL=(ROOT/'scripts/album_photo_dependency_catalog_v3.sql').read_text().strip()
 assert c.digest(p/'dependency-after.digest').replace('\t',':')==dep,'existing dependencies changed'
 R.SQL=old_sql
 c.execute("set local sakura.isolated_beta_fixture='true';\n"+draft,'Album catalog requires independent review')
 assert c.snapshot(p/'repeat-rollback.json')==before
 ctl=[str(bin_dir/'pg_ctl'),'-D',str(c.path)]
 subprocess.run(ctl+['-l',str(p/'server.log'),'-o',f"-k {p} -h '' -p {port}",'-w','start'],env=c.env,check=True,stdout=subprocess.DEVNULL)
 try:
  def album_test():
   subprocess.run([str(bin_dir/'psql'),'-X','-h',str(p),'-p',port,'-U','postgres','-d','postgres','-v','ON_ERROR_STOP=1','-f',str(ROOT/'tests/album_photo_beta_native_v3.sql')],env=c.env,check=True)
  album_test()
  if '--with-link-guard' in sys.argv[2:]:
   from v1_revocation_replay import exercise
   exercise(p,port,album_test)
 finally:subprocess.run(ctl+['-m','fast','-w','stop'],env=c.env,check=True,stdout=subprocess.DEVNULL)
 print('PASS isolated album candidate on beta155 replay; 371 exit components unchanged, default off, strict behavior')
