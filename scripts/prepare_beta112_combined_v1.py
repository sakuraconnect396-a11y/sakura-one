"""Rebuild offline combined candidates from exact beta112, no network or deployment.
The live beta112 has ranking enabled. Never deploy the reversed beta111 copy.
"""
from pathlib import Path
import sys,subprocess,hashlib,shutil
root=Path(__file__).resolve().parents[1];src=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve()
if out.exists() or src==out or src in out.parents:raise SystemExit('Use a fresh output directory')
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert h(src/'dist/index.html')=='7017a7547ba04b2e86aa862d10c8e308acbedfafd419e90e94e52f81269cd675'

assert h(src/'dist/sw.js')=='8861929ff8dfdc7f77870937d895baa50858ca309da680ef675c1e4678709b60'
out.mkdir();base=out/'base111';base.mkdir();shutil.copytree(src/'dist',base/'dist')
subprocess.run(['git','apply','--reverse',str(root/'docs/beta112-ranking-activation-v1.patch')],cwd=base,check=True)
assert h(base/'dist/index.html')=='4ae1c1dd0aeae139a80931a9409049e64c0b05406a1e417ce5a37784cec9c713'
assert h(base/'dist/sw.js')=='f5d4a976191144b07969087361a4e5f3fb1f2ea52e15023aef0c29a61dc700e9'
subprocess.run([sys.executable,str(root/'scripts/prepare_beta111_combined_v1.py'),str(base),str(out/'previous')],check=True)
print('Offline candidates reconstructed; do not deploy reversed source')
