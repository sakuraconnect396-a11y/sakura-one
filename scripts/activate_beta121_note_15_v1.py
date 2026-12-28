"""Exact beta120 → beta121. Preserve all chat/fees/rank assets."""
from pathlib import Path
import hashlib,sys
root=Path(__file__).resolve().parent.parent;dist=Path(sys.argv[1]).resolve()/'dist'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for f,d in {
'index.html':'6107d5ac18721d6f77733f03931a3c53cdf966b24713a3a8c99a210303d2ba3a',
'sw.js':'be6691bc8771c23986898b05ebee233eadff825fd18447db54777ad61adab8f1',
'team-notes-052.js':'57d5a4fc225c0866d0488aef0427cbc907a25d44ec130d32c329e69428e34a42',
'note-images-edge-v1.js':'ab2ae8c8d7a47572b89ce72f808cea9b9bb775704f44ea847a5ca7d8312cc4b4',
'note-image-edge-client-v1.js':'56d7fd42ed0e300cc97554c0da5d96b5d984eef9274218e802b5814797f6c89f',
'chat-scoped-settings-v1.mjs':'cccfd9bac9c706ec5b5bb7f73c8d26c904918c0510fae59fcbe68b12b79dd1ed',
'coach-sibling-fees-v1.mjs':'9785fbb8fd6702d536483316f55036f4750f7b6045bbc84bfb7caf6d449ed87d',
'coach-fee-enrollment-v1.mjs':'0d7a3d794ed0fe6770523647ad8d2d6ecdd5178d98ab06f411e08bbd42f32819',
'ranking-share-v1.mjs':'5686e0614fc538babb831d49005ffe2ee687e3633a726aacbe6907582eb3ceee'
}.items():assert h(dist/f)==d,f
p=dist/'index.html';s=p.read_text();assert s.count('更新120')==1;p.write_text(s.replace('更新120','更新121'))
sw=dist/'sw.js';t=sw.read_text();assert t.count('-ui120')==1;sw.write_text(t.replace('-ui120','-ui121'))
for src,dest in [('team-notes-image-15-v1.js','team-notes-052.js'),('note-images-edge-15-v1.js','note-images-edge-v1.js'),('note-image-edge-client-15-v1.js','note-image-edge-client-v1.js')]:
 (dist/dest).write_bytes((root/src).read_bytes())
for f in ['index.html','sw.js','team-notes-052.js','note-images-edge-v1.js','note-image-edge-client-v1.js']:print(f,h(dist/f))
