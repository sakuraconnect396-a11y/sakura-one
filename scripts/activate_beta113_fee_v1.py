"""Apply only the previously verified fee UI delta to exact beta112.
Requires guarded fee stages 4..9 already applied and checked in beta.
No live network or database calls.
"""
from pathlib import Path
import hashlib,sys,subprocess
source=Path(sys.argv[1]).resolve()
root=Path(__file__).resolve().parent.parent
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
dist=source/'dist';p=dist/'index.html';sw=dist/'sw.js'
assert h(p)=='7017a7547ba04b2e86aa862d10c8e308acbedfafd419e90e94e52f81269cd675'
assert h(sw)=='8861929ff8dfdc7f77870937d895baa50858ca309da680ef675c1e4678709b60'
patch=root/'docs/beta75-fee-integration-v1.patch'
assert h(patch)=='19d995facf6cac09cbb82a08d0820536cf174dd271523e7db47e1f6f811e6b40'
for name,digest in {
 'parent-fees-v1.mjs':'31d0dd123d9ef445f0b51af64af86707d051eb9a0ee42051e2d591327a19e05c',
 'coach-sibling-fees-v1.mjs':'0830d54a2077ef78e39fe177b4f47255bee4d947c9f0f99f3c4ad8d86179f718',
 'coach-fee-enrollment-v1.mjs':'67b3a9947aa1fa70c6e4a395fa2723ede4ee119e38dd2ec58952aedb6ed25d69',
 'coach-fee-deadlines-v1.mjs':'b23b968bc19b1e08d3dd3c38a077495d0ccc555a080a70d32ae5dbc21f40cfbf',
 'coach-fee-receipts-v1.mjs':'a27626e51398991ed5de120bf2afd1911afb90fd2b37d65d62b12a021fe4fbf2',
 'ranking-share-v1.mjs':'5686e0614fc538babb831d49005ffe2ee687e3633a726aacbe6907582eb3ceee'
}.items():assert h(dist/name)==digest,name
subprocess.run(['git','apply','--check',str(patch)],cwd=source,check=True)
subprocess.run(['git','apply',str(patch)],cwd=source,check=True)
s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
replace("api:coachSiblingFeesApi({request,list:scheduleRows037,team,active}),onSaved:clear});","api:coachSiblingFeesApi({request,list:scheduleRows037,team,active}),onSaved:clear,openCourseSettings:()=>{if(active()){setup.open=true;setup.scrollIntoView({block:'start'});heading.focus();}}});")
replace('<summary>月謝の兄弟割</summary>','<summary>月謝管理・兄弟割</summary>')
replace('SAKURA ONE · β版 0.52（更新112）','SAKURA ONE · β版 0.52（更新113）')
assert 'rankingShareCoachV1' in s and 'rpc/shared_distance_ranking' not in s
p.write_text(s)
t=sw.read_text();assert t.count('-ui112')==1;sw.write_text(t.replace('-ui112','-ui113'))
print(h(p),h(sw))
