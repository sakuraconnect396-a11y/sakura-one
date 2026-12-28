"""Reproducible, offline-only cutover for beta104 or its exact fee-overlay candidate."""
import sys,hashlib,subprocess
from pathlib import Path
src=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
variants={
 '5317fc7d572f2cea3201467c9408444d8e6e7a793a02bdaafe76ffe1ad2de5e2':'5cc09efd01ab809de472b2f66afb45a456043067f3a66fc4c7587b8a348a24b3',
 'da0c1490828fd3eedca454c18a4cfd23c747ed1e924abd97a24983a08dd5515b':'03fd875f97e85218a4f2ce6c41a6dc3d8eb45a31a38da5ed9f84ff65419eec21',
}
if out.exists() or src==out or src in out.parents:raise SystemExit('Use a new isolated output directory')
if sha(src/'index.html') not in variants:raise SystemExit('Unknown source index; rebase and retest')
for name,h in {'ranking-share-v1.mjs':'5686e0614fc538babb831d49005ffe2ee687e3633a726aacbe6907582eb3ceee','demo-ranking-share-v1.html':'94f99d984c91a5da38adc31c3d9f140acfb505d07d8a738b4f13e0285251b587'}.items():
 if sha(src/name)!=h:raise SystemExit('Unknown source '+name)
subprocess.run([sys.executable,str(Path(__file__).with_name('prepare_ranking_share_cutover_v1.py')),str(src),str(out)],check=True)
assert sha(out/'index.html')==variants[sha(src/'index.html')]
for p in src.iterdir():
 if p.is_file() and p.suffix in ('.html','.mjs','.js','.png','.webmanifest','.svg','.css') and p.name!='index.html':assert sha(p)==sha(out/p.name),p.name
print('Offline ranking candidate prepared; DB and public beta unchanged:',out)
