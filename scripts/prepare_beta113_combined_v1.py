"""Reconstruct isolated combined candidates from exact beta113.
Latest live beta includes fee and ranking features: never publish its reversed
copy; all future live changes must build a limited overlay on beta113 or newer.
"""
from pathlib import Path
import sys,subprocess,hashlib,shutil
root=Path(__file__).resolve().parents[1];src=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve()
if out.exists() or src==out or src in out.parents:raise SystemExit('Use a fresh output directory')
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert h(src/'dist/index.html')=='fbf0306d3d4375653434a926a154bd680e149f1ee81b7f45c95e07712162af5d'
assert h(src/'dist/sw.js')=='ecb79237cd9543f1d733a56b46d62d11d1f656b8ac9ec615b10d5ff8923a8930'
out.mkdir();base=out/'base112';base.mkdir();shutil.copytree(src/'dist',base/'dist')
subprocess.run(['git','apply','--reverse',str(root/'docs/beta113-fee-activation-v1.patch')],cwd=base,check=True)
assert h(base/'dist/index.html')=='7017a7547ba04b2e86aa862d10c8e308acbedfafd419e90e94e52f81269cd675'
assert h(base/'dist/sw.js')=='8861929ff8dfdc7f77870937d895baa50858ca309da680ef675c1e4678709b60'
subprocess.run([sys.executable,str(root/'scripts/prepare_beta112_combined_v1.py'),str(base),str(out/'previous')],check=True)
print('Offline candidates reconstructed; do not deploy reverted source')
