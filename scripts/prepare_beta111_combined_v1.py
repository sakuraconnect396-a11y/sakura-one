"""Rebuild exact beta111 combined candidates; no network or deployment."""
from pathlib import Path
import sys,subprocess,hashlib,shutil
root=Path(__file__).resolve().parents[1];src=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve()
if out.exists() or src==out or src in out.parents:raise SystemExit('Use a fresh output directory')
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert h(src/'dist/index.html')=='4ae1c1dd0aeae139a80931a9409049e64c0b05406a1e417ce5a37784cec9c713'
assert h(src/'dist/sw.js')=='f5d4a976191144b07969087361a4e5f3fb1f2ea52e15023aef0c29a61dc700e9'
out.mkdir();base=out/'base110';base.mkdir();shutil.copytree(src/'dist',base/'dist')
subprocess.run(['git','apply','--reverse',str(root/'docs/beta111-all-rank-v1.patch')],cwd=base,check=True)
assert h(base/'dist/index.html')=='f4125b83cc2002425d60f4e4d175011149c6a81a251dd9277ec4a20b2882c924'
assert h(base/'dist/sw.js')=='f748d0736f4c54b6f3ab16a303ea285c05b312384bf1d56ed04ad220f05c2991'
subprocess.run([sys.executable,str(root/'scripts/prepare_beta110_combined_v1.py'),str(base),str(out/'previous')],check=True)
for target in ('previous/previous/previous/integrated/combined/dist','previous/previous/previous/integrated/strict/dist','previous/previous/previous/integrated/loopback/dist','previous/previous/previous/chat'):
 dest=out/target/'index.html'
 subprocess.run([sys.executable,str(root/'scripts/coach_all_ranking_ui_v1.py'),str(dest)],check=True)
 print(target,h(dest))
print('Reconstructed beta111 isolated candidates; no live write or ranking activation')
