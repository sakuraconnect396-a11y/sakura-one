"""Exact beta119 -> beta120. No schema or team setting changes."""
from pathlib import Path
import hashlib,sys
root=Path(__file__).resolve().parent.parent;dist=Path(sys.argv[1]).resolve()/'dist'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for f,d in {
'index.html':'e4ff77bbb86b3cc7ed008caf52670c388a304e4fa198bc64730cf5d2f5b72741',
'sw.js':'c33769502dc34f809e624290a3cb1fa366c1c15395abfb1bc69f961fd84a5f0f',
'team-notes-052.js':'57d5a4fc225c0866d0488aef0427cbc907a25d44ec130d32c329e69428e34a42',
'chat-scoped-live-v1.mjs':'2e1025baf1aa06ab54afcf9af8adeafc33c8f8de5bc2bdd3e8413308c66ff72f',
'note-images-edge-v1.js':'ab2ae8c8d7a47572b89ce72f808cea9b9bb775704f44ea847a5ca7d8312cc4b4',
'note-image-edge-client-v1.js':'56d7fd42ed0e300cc97554c0da5d96b5d984eef9274218e802b5814797f6c89f',
'coach-sibling-fees-v1.mjs':'9785fbb8fd6702d536483316f55036f4750f7b6045bbc84bfb7caf6d449ed87d',
'coach-fee-enrollment-v1.mjs':'0d7a3d794ed0fe6770523647ad8d2d6ecdd5178d98ab06f411e08bbd42f32819',
'ranking-share-v1.mjs':'5686e0614fc538babb831d49005ffe2ee687e3633a726aacbe6907582eb3ceee'
}.items():assert h(dist/f)==d,f
p=dist/'index.html';s=p.read_text()
assert s.count("import('./chat-scoped-live-v1.mjs')")==1
s=s.replace("import('./chat-scoped-live-v1.mjs')","import('./chat-scoped-settings-v1.mjs')")
assert s.count('更新119')==1
p.write_text(s.replace('更新119','更新120'))
sw=dist/'sw.js';t=sw.read_text();assert t.count('-ui119')==1;sw.write_text(t.replace('-ui119','-ui120'))
f=dist/'chat-scoped-settings-v1.mjs';f.write_bytes((root/f.name).read_bytes())
for f in ['index.html','sw.js','chat-scoped-settings-v1.mjs']:print(f,h(dist/f))
