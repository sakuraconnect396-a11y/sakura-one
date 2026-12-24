"""Integration of actual beta candidate dispatcher with mocked Auth/Storage HTTP.
Requires freshly unpacked PG17 binaries and pinned Node pg, fixture only.
"""
import os,sys,tempfile,subprocess
from pathlib import Path
import beta155_scale_native as B
import ranking_native_cutover_v1 as R
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from generate_note_image_15_v1 import functions
bin_dir=Path(sys.argv[1]).resolve();node=Path(sys.argv[2]).resolve()
with tempfile.TemporaryDirectory(prefix='album-edge-native-') as d:
 root=Path(d);c=B.prepare(bin_dir,root)
 c.execute('update private.note_image_edge_gate_v1 set enabled=true where singleton;'+functions())
 c.execute("alter table storage.buckets add column versioning_status text not null default 'DISABLED';")
 old=R.SQL;R.SQL=(ROOT/'scripts/album_photo_dependency_catalog_v3.sql').read_text().strip()
 assert c.digest(root/'dependency.digest').replace('\t',':')=='43:fbb8b98d12e9d9db87035a6a8a0a3340';R.SQL=old
 before=c.snapshot(root/'before.json')
 c.execute("set local sakura.isolated_beta_fixture='true';\n"+(ROOT/'drafts/album_photo_beta_live_candidate_v3.sql').read_text())
 assert c.snapshot(root/'after.json')==before
 def uid(n):return f"'99999999-9999-4999-8999-{n:012d}'::uuid"
 c.execute("update private.album_photo_gate_v3 set enabled=true;"+
  "insert into auth.users(id) values "+','.join('('+uid(n)+')' for n in range(1,5))+";"+
  "insert into auth.sessions(id,user_id) values "+','.join('('+uid(n+10)+','+uid(n)+')' for n in range(1,5))+";"+
  f"insert into public.teams(id,name) values({uid(101)},'Fixture A'),({uid(102)},'Fixture B');"+
  "insert into public.team_members(team_id,user_id,role) values "+','.join(f"({uid(t)},{uid(a)},'{role}')" for t,a,role in [(101,1,'coach'),(101,2,'athlete'),(101,3,'parent'),(102,4,'coach')])+";"+
  f"insert into public.athletes(id,team_id,user_id,status,name) values({uid(601)},{uid(101)},{uid(2)},'active','Fixture Athlete');"+
  f"insert into public.parent_links(team_id,athlete_id,parent_user_id) values({uid(101)},{uid(601)},{uid(3)});")
 ctl=[str(bin_dir/'pg_ctl'),'-D',str(c.path)]
 subprocess.run(ctl+['-l',str(root/'server.log'),'-o',"-k '' -h 127.0.0.1 -p 55445",'-w','start'],check=True,env=c.env,stdout=subprocess.DEVNULL)
 try:
  subprocess.run(['node',str(ROOT/'tests/album-photo-edge-native-v3.mjs')],env=dict(c.env,PG_NODE_CLIENT=str(node)),check=True)
 finally:subprocess.run(ctl+['-m','fast','-w','stop'],env=c.env,check=True,stdout=subprocess.DEVNULL)
