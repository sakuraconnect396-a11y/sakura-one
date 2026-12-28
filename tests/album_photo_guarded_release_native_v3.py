"""Guard, mismatch rollback, native dump/restore and actual role sentinel rehearsal.
Only an independent disposable PostgreSQL replay. No cloud or user data.
"""
from pathlib import Path
import sys,tempfile,subprocess
from album_photo_release_fingerprint_v3 import prepare,ROOT
sys.path.insert(0,str(ROOT/'scripts'))
from generate_album_photo_guard_v3 import make,expression,DEPENDENCY,EXIT,BEFORE,AFTER
from generate_album_photo_enable_v3 import make as toggle
bin_dir=Path(sys.argv[1]);guard=make()
assert guard==(ROOT/'drafts/album_photo_guarded_beta_20261225.sql').read_text()
port='55445'
with tempfile.TemporaryDirectory(prefix='album-guarded-') as d:
 p=Path(d);c=prepare(bin_dir,p);ctl=[str(bin_dir/'pg_ctl'),'-D',str(c.path)]
 subprocess.run(ctl+['-l',str(p/'server.log'),'-o',f"-k '' -h 127.0.0.1 -p {port}",'-w','start'],env=c.env,check=True,stdout=subprocess.DEVNULL)
 try:
  def cmd(prog,params,**kw):
   return subprocess.run([str(bin_dir/prog),*params],env=c.env,text=True,**kw)
  conn=['-h','127.0.0.1','-p',port,'-U','postgres']
  def sql(s,db='postgres',error=None):
   r=cmd('psql',['-XAtq',*conn,'-d',db,'-v','ON_ERROR_STOP=1','-f','-'],input=s,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90)
   if error:assert r.returncode and error in r.stderr,(r.returncode,r.stderr,error)
   elif r.returncode:raise AssertionError(r.stderr)
   return r.stdout.strip()
  def fp(db='postgres'):
   return sql('set search_path=pg_catalog,public; select ('+expression('dependencies')+'),('+expression('existing')+'),('+expression('album')+');',db)
  baseline=DEPENDENCY+'|'+EXIT+'|'+BEFORE;after=DEPENDENCY+'|'+EXIT+'|'+AFTER
  assert fp()==baseline,fp()
  # Populate a fictional existing team and coach (no actual account); preserve the existing note table digest.
  sql("insert into auth.users(id) values('88888888-8888-4888-8888-888888888888');insert into public.teams(id,name) values('88888888-8888-4888-8888-888888888801','架空既存チーム');insert into public.team_members(team_id,user_id,role) values('88888888-8888-4888-8888-888888888801','88888888-8888-4888-8888-888888888888','coach');")
  def data(db='postgres'):
   return sql("select md5((select coalesce(jsonb_agg(r order by id),'[]') from public.teams r)::text),md5((select coalesce(jsonb_agg(r order by team_id,user_id),'[]') from public.team_members r)::text),md5((select coalesce(jsonb_agg(r order by id),'[]') from public.team_note_images_v1 r)::text);",db)
  existing=data()
  # A genuine dependency drift is rejected before any DDL.
  sql("alter table storage.buckets alter column versioning_status drop not null;")
  sql(guard,error='Album before dependencies mismatch')
  assert sql("select to_regclass('private.album_photo_gate_v3') is null;")=='t'
  sql("alter table storage.buckets alter column versioning_status set not null;")
  assert fp()==baseline
  # Inject a permission drift to the new candidate BEFORE the post-fingerprint.
  mutated=guard.replace('-- ALBUM_AFTER_GUARD','grant select on private.album_photo_media_v3 to authenticated;\n-- ALBUM_AFTER_GUARD')
  sql(mutated,error='Album after album mismatch')
  assert fp()==baseline and data()==existing
  # Backup/restore the full independent database, not a real Supabase backup.
  dump=p/'before.dump'
  cmd('pg_dump',[*conn,'-d','postgres','-Fc','-f',str(dump)],check=True,timeout=90)
  sql('create database album_restore;')
  cmd('pg_restore',[*conn,'-d','album_restore','--exit-on-error',str(dump)],check=True,timeout=90)
  assert fp('album_restore')==baseline and data('album_restore')==existing
  # Apply the exact guard via normal TCP roles to the restored DB.
  sql(guard,'album_restore')
  assert fp('album_restore')==after and data('album_restore')==existing
  sql(guard,'album_restore',error='Album before album mismatch')
  assert fp('album_restore')==after and data('album_restore')==existing
  assert sql("select enabled from private.album_photo_gate_v3;",'album_restore')=='f'
  # The independent rich authorization/lifecycle test is transactional.
  r=cmd('psql',['-X',*conn,'-d','album_restore','-v','ON_ERROR_STOP=1','-f',str(ROOT/'tests/album_photo_beta_native_v3.sql')],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90)
  assert r.returncode==0,r.stderr
  assert 'PASS album actual-schema candidate behavior' in r.stdout and fp('album_restore')==after and data('album_restore')==existing
  # Initial enable and emergency stop change the gate only. Duplicate enable is rejected.
  for mode,name in [(True,'initial_enable'),(False,'emergency_disable')]:
   assert toggle(mode)==(ROOT/f'drafts/album_photo_{name}_beta_20261225.sql').read_text()
  sql(toggle(True),'album_restore');assert sql("select enabled from private.album_photo_gate_v3;",'album_restore')=='t'
  assert fp('album_restore')==after and data('album_restore')==existing
  sql(toggle(True),'album_restore',error='Album activation is not initial/empty')
  sql(toggle(False),'album_restore');assert sql("select enabled from private.album_photo_gate_v3;",'album_restore')=='f'
  # A nonempty album cannot be re-enabled by the initial-only script.
  sql("insert into private.album_photo_albums_v3(team_id,title,created_by,request_id) values('88888888-8888-4888-8888-888888888801','架空行','88888888-8888-4888-8888-888888888888','88888888-8888-4888-8888-888888888899');",'album_restore')
  sql(toggle(True),'album_restore',error='Album activation is not initial/empty')
  assert sql("select enabled from private.album_photo_gate_v3;",'album_restore')=='f'
  assert sql("select count(*) from private.album_photo_albums_v3;",'album_restore')=='1'
  sql(toggle(False),'album_restore')
  assert sql("select count(*) from private.album_photo_albums_v3;",'album_restore')=='1'
  # Restore again to prove rollback to the pre-migration backup removes only new schema.
  sql('drop database album_restore;create database album_restore;')
  cmd('pg_restore',[*conn,'-d','album_restore','--exit-on-error',str(dump)],check=True,timeout=90)
  assert fp('album_restore')==baseline and data('album_restore')==existing
  print('PASS exact 43/371 unchanged, 0→72 catalog, pre drift/after ACL injection rollback, real role sentinel, duplicate refusal, full synthetic database dump/restore, rollback to original backup, lifecycle regression',flush=True)
 finally:subprocess.run(ctl+['-m','fast','-w','stop'],env=c.env,check=True,stdout=subprocess.DEVNULL)
