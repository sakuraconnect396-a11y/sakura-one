"""Reproduce the isolated beta107 candidates from beta108, which changes only
the footer/offline cache version and adds a fictional standalone demo.
No network, database access, deployment or remote writes."""
import hashlib,shutil,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve()
if out.exists() or src==out or src in out.parents:raise SystemExit('Use a new isolated output folder')
def h(path):return hashlib.sha256(path.read_bytes()).hexdigest()
for file,expected in {
 'index.html':'b428d01b0c9ff5c8ba20759fd34303c816485c5e00540a19e0798a9c4faf08ff',
 'sw.js':'b853344968b4bafabdf520cb545f9f8dda47daa17d693fc5884f511c74f2a33d',
 'demo-scoped-chat-v1.html':'027d3968318366dfeaa256721cd9e1a7f22061be28a05791bac3897e7cb146a5'
}.items():
 if h(src/'dist'/file)!=expected:raise SystemExit('Unknown beta108 source file '+file)
out.mkdir();base=out/'beta107';base.mkdir();shutil.copytree(src/'dist',base/'dist')
for file,new,old,expected in [
 ('index.html','β版 0.52（更新108）','β版 0.52（更新107）','dc426070b112a7b5c9ce1ac6c0347e4152d27b5e286a06b1baa87a61df628a24'),
 ('sw.js','offline-e0a4f43fc24f-ui108','offline-e0a4f43fc24f-ui107','3f3c2e9a55b1967cf038c87bcc90f983460756365ecd057f3ad77a4906f02357')
]:
 path=base/'dist'/file;text=path.read_text();assert text.count(new)==1;path.write_text(text.replace(new,old));assert h(path)==expected
(base/'dist/demo-scoped-chat-v1.html').unlink()
subprocess.run([sys.executable,str(root/'scripts/prepare_beta107_combined_v1.py'),str(base),str(out/'integrated')],check=True)
subprocess.run([sys.executable,str(root/'scripts/prepare_beta107_scoped_chat_v1.py'),str(out/'integrated/loopback/dist'),str(out/'chat')],check=True)
assert h(out/'chat/index.html')=='deaef020dcef2357ffad588bc45742896820d6c52b470d9f508c0538bbf5779b'
print('Prepared exact beta108 isolated candidates; live source untouched:',out)
