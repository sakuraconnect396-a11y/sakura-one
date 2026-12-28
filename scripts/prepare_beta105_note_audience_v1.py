"""Exact isolated note audience cutover for beta105, with optional fee/ranking overlays.
Never run against a database or overwrite a deployed package.
"""
import sys,hashlib,shutil
from pathlib import Path
src=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
variants={'a7c7583d924cd9d8cf885bee5b4ca0c5c783d49e3b7a9fcb16624e649db75e3d','7756b310a0076a9599c4eb3103a91d157b5d7be54dc80c17e3cc1743259ab27f','7bc71bbd0ba89ae0b3d0e8c08d4ef546a29eb72db60f5b5bae7862251131c128','682dd79d9d4e3dfdbdf59a1338495ff7e3b2cdba76a192f62dd728169373ffdc'}
if out.exists() or out==src or src in out.parents:raise SystemExit('Use new isolated output')
if sha(src/'index.html') not in variants:raise SystemExit('Unknown beta105 index')
for f,h in {'team-notes-052.js':'356799a5de2ff1f6fa311517de6c7b8c782178e36126fcb724f619419ea4e71c','team-notes-audience-preview-v1.js':'b21edf8a1fd8ae91636ff0fe5b909c01eed2ddf625e44b9b9d743a9fb42ce483','demo-note-audience-v1.html':'eb86427af7b521410125da1b0872850602343f3ade16930f1ebd7e38a8315e4e'}.items():
 if sha(src/f)!=h:raise SystemExit('Unknown source '+f)
shutil.copytree(src,out)
shutil.copy2(src/'team-notes-audience-preview-v1.js',out/'team-notes-052.js')
assert sha(out/'team-notes-052.js')==sha(src/'team-notes-audience-preview-v1.js')
for p in src.rglob('*'):
 if p.is_file() and p.name!='team-notes-052.js':assert sha(p)==sha(out/p.relative_to(src)),p
print('Offline note audience candidate, DB and live beta unchanged:',out)
