"""Independently calculate expected album-only fingerprints; no real data/provider."""
from pathlib import Path
import sys,tempfile
import beta155_scale_native as B
import ranking_native_cutover_v1 as R
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from generate_note_image_15_v1 import functions
def prepare(bin_dir,p):
 c=B.prepare(bin_dir,p)
 c.execute('update private.note_image_edge_gate_v1 set enabled=true where singleton;'+functions())
 c.execute("alter table storage.buckets add column versioning_status text not null default 'DISABLED';")
 return c
def digest(c,p,catalog,tag):
 old=R.SQL;R.SQL=(ROOT/'scripts'/catalog).read_text().strip().removesuffix(';')
 try:
  # Empty catalog yields SQL NULL md5; treat as deterministic empty hash.
  c.execute("set local search_path=pg_catalog,public; copy (select count(*),md5(coalesce(string_agg(component||':'||md5(contract::text),E'\\n' order by component collate \"C\"),'')) from ("+R.SQL+") s) to '"+str(p/(tag+'.digest'))+"';")
  return (p/(tag+'.digest')).read_text().strip().replace('\t',':')
 finally:R.SQL=old
def check(c,p,tag):
 return (digest(c,p,'album_photo_dependency_catalog_v3.sql',tag+'-deps'),digest(c,p,'reviewed_exit_release_catalog_v1.sql',tag+'-exit'),digest(c,p,'album_photo_release_catalog_v3.sql',tag+'-album'))
if __name__=='__main__':
 with tempfile.TemporaryDirectory(prefix='album-release-fingerprint-') as d:
  p=Path(d);c=prepare(Path(sys.argv[1]),p)
  before=check(c,p,'before');print('BEFORE',before,flush=True)
  c.execute("set local sakura.isolated_beta_fixture='true';\n"+(ROOT/'drafts/album_photo_beta_live_candidate_v3.sql').read_text())
  after=check(c,p,'after');print('AFTER',after,flush=True)
  assert before[:2]==after[:2]
