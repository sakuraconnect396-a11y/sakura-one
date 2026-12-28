"""Reproduce exact beta109 and offline combined candidates; no network or writes outside output."""
from pathlib import Path
import sys, subprocess, hashlib, shutil
root=Path(__file__).resolve().parents[1]
src=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve()
if out.exists() or src==out or src in out.parents:raise SystemExit('Use a fresh output directory')
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert h(src/'dist/index.html')=='d6b43a7dd920870609934094333daf53451599af0c096617d7c4d18130ca14de'
assert h(src/'dist/sw.js')=='ef9103d6c9e46500adc080e639864e1085d584e1937913b0df05396f302e3316'
out.mkdir();base=out/'base108';base.mkdir()
shutil.copytree(src/'dist',base/'dist')
subprocess.run(['git','apply','--reverse',str(root/'docs/beta109-ranking-menu-v1.patch')],cwd=base,check=True)
assert h(base/'dist/index.html')=='b428d01b0c9ff5c8ba20759fd34303c816485c5e00540a19e0798a9c4faf08ff'
assert h(base/'dist/sw.js')=='b853344968b4bafabdf520cb545f9f8dda47daa17d693fc5884f511c74f2a33d'
subprocess.run([sys.executable,str(root/'scripts/prepare_beta108_combined_v1.py'),str(base),str(out/'previous')],check=True)
for target in ('integrated/combined/dist','integrated/strict/dist','integrated/loopback/dist','chat'):
 dest=out/'previous'/target/'index.html'
 subprocess.run([sys.executable,str(root/'scripts/group_ranking_menu_v1.py'),str(dest)],check=True)
 print(target,h(dest))
print('Reconstructed beta109 isolated candidates; actual ranking activation not performed')
