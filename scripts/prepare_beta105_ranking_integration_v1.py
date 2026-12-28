"""Reproducible, offline-only cutover for beta105 or its exact fee-overlay candidate."""
import sys,hashlib,subprocess
from pathlib import Path
src=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
variants={
 'a7c7583d924cd9d8cf885bee5b4ca0c5c783d49e3b7a9fcb16624e649db75e3d':'7bc71bbd0ba89ae0b3d0e8c08d4ef546a29eb72db60f5b5bae7862251131c128',
 '7756b310a0076a9599c4eb3103a91d157b5d7be54dc80c17e3cc1743259ab27f':'682dd79d9d4e3dfdbdf59a1338495ff7e3b2cdba76a192f62dd728169373ffdc',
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
