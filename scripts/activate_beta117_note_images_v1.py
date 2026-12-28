"""Exact beta116→117 image UI only. Run after verified guarded DB/Edge cutover.
No credential or network operations; preserve fee/rank/audience connection."""
from pathlib import Path
import hashlib,sys
root=Path(__file__).resolve().parent.parent
dist=Path(sys.argv[1]).resolve()/'dist'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for f,d in {
'index.html':'d35e11870407d394f4c2019308138ce22ff2f8a427df0691adb482bbd75578b1',
'sw.js':'f48de0e2f0118e0b4e2786b37cd0aed5c50a4e2228fa4266269b3abebc17b556',
'team-notes-052.js':'7d2b9e45388b09f5b2825543958ddbd91e90a7b30cc9ad180fa41d5c89ec232f',
'note-images-v1.js':'1f527e8e053760efed210b5588792915e42a908731f81f8c4b67828690d73de0',
'coach-sibling-fees-v1.mjs':'9785fbb8fd6702d536483316f55036f4750f7b6045bbc84bfb7caf6d449ed87d',
'coach-fee-enrollment-v1.mjs':'0d7a3d794ed0fe6770523647ad8d2d6ecdd5178d98ab06f411e08bbd42f32819',
'ranking-share-v1.mjs':'5686e0614fc538babb831d49005ffe2ee687e3633a726aacbe6907582eb3ceee'
}.items():assert h(dist/f)==d,f
p=dist/'index.html';s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
replace('<script src="./team-notes-052.js"></script>','<script src="./note-images-edge-v1.js"></script><script src="./note-image-edge-client-v1.js"></script><script src="./team-notes-052.js"></script>')
replace("createTeamNotes052($('teamNotes052'),request,null,{requireAudience:true})","createTeamNotes052($('teamNotes052'),request,location.origin==='https://sakura-one-beta.sproutingchicory65.chatgpt.site'?createNoteImageEdgeClientV1({origin:location.origin,getSession:()=>token,edge:{endpoint:'https://ueyiqauadzsghsvwchhj.supabase.co/functions/v1/note-images-v1',publicKey:key}}):null,{requireAudience:true})")
replace('SAKURA ONE · β版 0.52（更新116）','SAKURA ONE · β版 0.52（更新117）')
p.write_text(s)
sw=dist/'sw.js';s=sw.read_text();assert s.count('-ui116')==1;sw.write_text(s.replace('-ui116','-ui117'))
for f in ['note-images-edge-v1.js','note-image-edge-client-v1.js']:assert not (dist/f).exists();(dist/f).write_bytes((root/f).read_bytes())
for f in ['index.html','sw.js','note-images-edge-v1.js','note-image-edge-client-v1.js']:print(f,h(dist/f))
