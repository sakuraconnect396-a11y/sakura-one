"""Build exact offline beta103 ranking candidate (with or without fee overlay).
Never deploy, contact database, or mutate source; the new database API isn't live.
"""
import sys,hashlib,tempfile,shutil,subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
variants={
 '0c2c9b917f673279270dce7cf32818a20e06c66c67ee3c38558e256820d5efb4':'d6ddc8e9a51a4980b98908b8cd3b075633d00408ab465ce25ddfc2bb466c70ea',
 'deffc7fe5f5c4d55107514ecc9e591bf242d2b045697130cb00c2e47f7de577e':'35fc8c326414da723d04a180f10a8088c75d073dc04735b4d76c260dbcbda0c7',
}
if out.exists() or src==out or src in out.parents:raise SystemExit('Use a new isolated output directory')
if sha(src/'index.html') not in variants:raise SystemExit('Unknown source index; rebase and retest')
expected={'ranking-share-v1.mjs':'3a96b123dc90dd81d99ceb6711744e90781cbf69556bcfa93a861c4eb1205517','demo-ranking-share-v1.html':'66a918db1d92bdaec587708f8a10c99912165966e83e64ae20989a4b74f4614b'}
for name,h in expected.items():
 if sha(src/name)!=h:raise SystemExit('Unknown source '+name)
new={'ranking-share-v1.mjs':'5686e0614fc538babb831d49005ffe2ee687e3633a726aacbe6907582eb3ceee','demo-ranking-share-v1.html':'94f99d984c91a5da38adc31c3d9f140acfb505d07d8a738b4f13e0285251b587'}
for name,h in new.items():
 if sha(root/name)!=h:raise SystemExit('Candidate module differs '+name)
with tempfile.TemporaryDirectory(prefix='ranking-cutover-') as tmp:
 stage=Path(tmp)/'source';shutil.copytree(src,stage)
 for name in new:shutil.copy2(root/name,stage/name)
 subprocess.run([sys.executable,str(root/'scripts/prepare_ranking_share_cutover_v1.py'),str(stage),str(out)],check=True)
 assert sha(out/'index.html')==variants[sha(src/'index.html')]
 for name,h in new.items():assert sha(out/name)==h
 for p in src.iterdir():
  if p.is_file() and p.suffix in ('.html','.mjs','.js','.png','.webmanifest','.svg','.css') and p.name not in ['index.html',*new]:assert sha(p)==sha(out/p.name),p.name
print('Offline ranking candidate prepared; DB and public beta unchanged:',out)
