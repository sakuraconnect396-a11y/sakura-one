"""Exact beta115→116 audience-only cutover. Requires guarded beta SQL success.
No image server enabled. Preserve monthly fees and rankings.
"""
from pathlib import Path
import hashlib,sys
root=Path(__file__).resolve().parent.parent
dist=Path(sys.argv[1]).resolve()/'dist'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for f,d in {
'index.html':'ddcaa4e4ebefd12e7feefa6f02bd5cb25e470d29abc56306ac74384f94f46ba0',
'sw.js':'b906f5d4f36ab4f00cd5eb42493b30fba4795fa99a1614a9b705cd05545d097d',
'team-notes-052.js':'356799a5de2ff1f6fa311517de6c7b8c782178e36126fcb724f619419ea4e71c',
'team-notes-images-preview-v1.js':'7d2b9e45388b09f5b2825543958ddbd91e90a7b30cc9ad180fa41d5c89ec232f',
'coach-sibling-fees-v1.mjs':'9785fbb8fd6702d536483316f55036f4750f7b6045bbc84bfb7caf6d449ed87d',
'coach-fee-enrollment-v1.mjs':'0d7a3d794ed0fe6770523647ad8d2d6ecdd5178d98ab06f411e08bbd42f32819',
'ranking-share-v1.mjs':'5686e0614fc538babb831d49005ffe2ee687e3633a726aacbe6907582eb3ceee'
}.items():assert h(dist/f)==d,f
p=dist/'index.html';s=p.read_text()
a="createTeamNotes052($('teamNotes052'),request)";b="createTeamNotes052($('teamNotes052'),request,null,{requireAudience:true})"
assert s.count(a)==1 and s.count('SAKURA ONE · β版 0.52（更新115）')==1
p.write_text(s.replace(a,b).replace('SAKURA ONE · β版 0.52（更新115）','SAKURA ONE · β版 0.52（更新116）'))
sw=dist/'sw.js';s=sw.read_text();assert s.count('-ui115')==1;sw.write_text(s.replace('-ui115','-ui116'))
(dist/'team-notes-052.js').write_bytes((dist/'team-notes-images-preview-v1.js').read_bytes())
for f in ['index.html','sw.js','team-notes-052.js']:print(f,h(dist/f))
