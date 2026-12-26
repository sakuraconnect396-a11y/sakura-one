"""Rebuild the beta107 monthly fees, ranking, strict-note and image candidates offline.
No network, remote writes, deployment or database access.
"""
import hashlib,shutil,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve()
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(*args,cwd=None):subprocess.run(args,cwd=cwd,check=True)
def apply(folder,patch,reverse=False):
 args=['git','apply']+(['--reverse'] if reverse else [])
 run(*args,'--check',str(patch),cwd=folder);run(*args,str(patch),cwd=folder)
if out.exists() or src==out or src in out.parents:raise SystemExit('Use new isolated output')
for name,expected in {
 'beta107-ui-v1.patch':'4581314def06ba57e9b889379b906429f94328dd2f6587a94d4fd76d90ec84fc',
 'beta107-ui-combined-v1.patch':'2591b27de9fd5b54368564e7db8150528749e48f4601a597b8689c9928279076',
 'beta107-ui-loopback-v1.patch':'a7977c63a43bd4e34b1aeda765e4d05502f6dba1473f7419d48bb97c9ce89ff2'
}.items():
 if digest(root/'docs'/name)!=expected:raise SystemExit('Unknown UI patch: '+name)
for file,expected in {
 'index.html':'dc426070b112a7b5c9ce1ac6c0347e4152d27b5e286a06b1baa87a61df628a24',
 'coach-sibling-fees-v1.mjs':'0830d54a2077ef78e39fe177b4f47255bee4d947c9f0f99f3c4ad8d86179f718',
 'demo-ranking-picker-v1.html':'06fd1b49beaae946ed4a1e5b27e8622ca84f600bc8ee5db6d7e4838e5af50a0a',
 'sw.js':'3f3c2e9a55b1967cf038c87bcc90f983460756365ecd057f3ad77a4906f02357'
}.items():
 if digest(src/'dist'/file)!=expected:raise SystemExit('Unknown beta107 source: '+file)
out.mkdir();base=out/'base106';base.mkdir();shutil.copytree(src/'dist',base/'dist')
apply(base,root/'docs/beta107-ui-v1.patch',True)
assert digest(base/'dist/index.html')=='e8757b20ba254373a25df2bc71176287b0ffc09478249795615c3646cb10ec74'
fee=out/'fee106';combined=out/'combined';combined.mkdir()
run(sys.executable,str(root/'scripts/prepare_beta106_fee_integration_v1.py'),str(base),str(fee))
run(sys.executable,str(root/'scripts/prepare_beta106_ranking_integration_v1.py'),str(fee/'dist'),str(combined/'dist'))
strict=out/'strict';strict.mkdir();loopback=out/'loopback';loopback.mkdir()
run(sys.executable,str(root/'scripts/prepare_note_images_fixture_v1.py'),str(combined/'dist'),str(strict/'dist'),'--strict-only')
run(sys.executable,str(root/'scripts/prepare_note_images_fixture_v1.py'),str(combined/'dist'),str(loopback/'dist'))
for target,patch in [(combined,'beta107-ui-combined-v1.patch'),(strict,'beta107-ui-combined-v1.patch'),(loopback,'beta107-ui-loopback-v1.patch')]:
 apply(target,root/'docs'/patch)
assert digest(combined/'dist/index.html')=='00d7be34da60520a3958f437db42d0110d9f2045ed265649f5591d742c7fe6f7'
assert digest(strict/'dist/index.html')=='1ab60892da6070459ea5fd969eeeaa5c99a50dd3f0037822f385692f539588d2'
assert digest(loopback/'dist/index.html')=='c9d72fe4d60866a7f4de56d98f5cd4517c6b3f2f8406a9d43a6a6462979c532d'
assert 'synthetic-key-not-valid' in (loopback/'dist/index.html').read_text()
print('Offline combined/strict/image loopback prepared:',out)
