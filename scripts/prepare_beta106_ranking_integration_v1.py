"""Reproducible, offline-only cutover for beta106 or its exact fee-overlay candidate."""
import sys,hashlib,subprocess
from pathlib import Path
src=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
variants={
 'e8757b20ba254373a25df2bc71176287b0ffc09478249795615c3646cb10ec74':'64214654103838d04bb700d94cabd1f2c4f2b1d0e8745bb598ee625b716bbcdc',
 'd5c8847d82c6c20686fdc8d593aab56a8319c5ca325c9fd0a6c32079deaf68dc':'b98712ab48b4b4c853dc9a8525c68cfff622980e8a4b3053b7fd3b5b9e7587e3',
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
