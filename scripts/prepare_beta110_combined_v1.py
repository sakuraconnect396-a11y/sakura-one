"""Rebuild exact beta110 combined candidates, offline and without real credentials."""
from pathlib import Path
import sys, subprocess, hashlib, shutil
root=Path(__file__).resolve().parents[1]
src=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve()
if out.exists() or src==out or src in out.parents:raise SystemExit('Use a fresh output directory')
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert h(src/'dist/index.html')=='f4125b83cc2002425d60f4e4d175011149c6a81a251dd9277ec4a20b2882c924'
assert h(src/'dist/sw.js')=='f748d0736f4c54b6f3ab16a303ea285c05b312384bf1d56ed04ad220f05c2991'
out.mkdir();base=out/'base109';base.mkdir()
shutil.copytree(src/'dist',base/'dist')
subprocess.run(['git','apply','--reverse',str(root/'docs/beta110-distance-ui-v1.patch')],cwd=base,check=True)
assert h(base/'dist/index.html')=='d6b43a7dd920870609934094333daf53451599af0c096617d7c4d18130ca14de'
assert h(base/'dist/sw.js')=='ef9103d6c9e46500adc080e639864e1085d584e1937913b0df05396f302e3316'
subprocess.run([sys.executable,str(root/'scripts/prepare_beta109_combined_v1.py'),str(base),str(out/'previous')],check=True)
for target in ('previous/integrated/combined/dist','previous/integrated/strict/dist','previous/integrated/loopback/dist','previous/chat'):
 dest=out/'previous'/target/'index.html'
 subprocess.run([sys.executable,str(root/'scripts/coach_distance_ranking_ui_v1.py'),str(dest)],check=True)
 print(target,h(dest))
print('Reconstructed beta110 isolated candidates; no live write or ranking activation')
