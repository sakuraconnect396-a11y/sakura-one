"""Exact beta117→118: nonblocking image readiness, note focus and accessible home.
No backend/schema changes."""
from pathlib import Path
import hashlib,sys
root=Path(__file__).resolve().parent.parent;dist=Path(sys.argv[1]).resolve()/'dist'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for f,d in {
'index.html':'1e61c2ac8c80500022707d9aacbf7522d2e60129c7d1ea84a9064205cfc85fc0',
'sw.js':'4d3c795b281b36d5605ba001a05b7079ab38e070b9525dc0206a85f6671923ce',
'team-notes-052.js':'7d2b9e45388b09f5b2825543958ddbd91e90a7b30cc9ad180fa41d5c89ec232f',
'note-images-edge-v1.js':'3e961a87ac74887a387e0ee90c2ec7a5715d1190209c18f73526d8602c5694ba',
'note-image-edge-client-v1.js':'8bd82602918784400431474be727007422e636b872b5e9a5fef0db5132dd1760',
'coach-sibling-fees-v1.mjs':'9785fbb8fd6702d536483316f55036f4750f7b6045bbc84bfb7caf6d449ed87d',
'coach-fee-enrollment-v1.mjs':'0d7a3d794ed0fe6770523647ad8d2d6ecdd5178d98ab06f411e08bbd42f32819',
'ranking-share-v1.mjs':'5686e0614fc538babb831d49005ffe2ee687e3633a726aacbe6907582eb3ceee'
}.items():assert h(dist/f)==d,f
p=dist/'index.html';s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
replace(" best.className=coach||!athlete?'primary':'soft';"," best.setAttribute('aria-label',best.textContent);\n best.className=coach||!athlete?'primary':'soft';")
replace("button.textContent=label;\n  const icon=scheduleElement037","button.textContent=label;button.setAttribute('aria-label',label);\n  const icon=scheduleElement037")
replace('SAKURA ONE · β版 0.52（更新117）','SAKURA ONE · β版 0.52（更新118）')
p.write_text(s);sw=dist/'sw.js';t=sw.read_text();assert t.count('-ui117')==1;sw.write_text(t.replace('-ui117','-ui118'))
for src,dest in [('team-notes-image-guide-v1.js','team-notes-052.js'),('note-images-edge-v1.js','note-images-edge-v1.js'),('note-image-edge-client-v1.js','note-image-edge-client-v1.js')]:
 (dist/dest).write_bytes((root/src).read_bytes())
for f in ['index.html','sw.js','team-notes-052.js','note-images-edge-v1.js','note-image-edge-client-v1.js']:print(f,h(dist/f))
