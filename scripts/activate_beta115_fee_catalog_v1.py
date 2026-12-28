"""Apply only the guarded course-catalog refresh on the connected beta114.
The input must be the verified beta114 checkout. Do not change DB or ranking.
"""
from pathlib import Path
import hashlib,sys
root=Path(__file__).resolve().parent.parent
dist=Path(sys.argv[1]).resolve()/'dist'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
expected={
 'index.html':'aa52dc3bb10932adf7c69946894c6955b8413150eba9b24b128a8fca6c65bd33',
 'sw.js':'90eeb13237bc42d4880a44bac8aaf14ec928005c16e2ce70763f9c1c9f71a341',
 'coach-sibling-fees-v1.mjs':'0830d54a2077ef78e39fe177b4f47255bee4d947c9f0f99f3c4ad8d86179f718',
 'coach-fee-enrollment-v1.mjs':'67b3a9947aa1fa70c6e4a395fa2723ede4ee119e38dd2ec58952aedb6ed25d69',
 'ranking-share-v1.mjs':'5686e0614fc538babb831d49005ffe2ee687e3633a726aacbe6907582eb3ceee'
}
for name,digest in expected.items():assert sha(dist/name)==digest,name
p=dist/'index.html';s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
replace("   mountCoachSiblingFees(root,{active,teamLabel:","   const siblingEditor=mountCoachSiblingFees(root,{active,teamLabel:")
replace("api:coachFeeEnrollmentApi({rpc,team,list:scheduleRows037,active:setupActive}),onChanged:clear});","api:coachFeeEnrollmentApi({rpc,team,list:scheduleRows037,active:setupActive}),onChanged:()=>{clear();siblingEditor.refreshCatalog();}});")
replace('SAKURA ONE · β版 0.52（更新114）','SAKURA ONE · β版 0.52（更新115）')
p.write_text(s)
sw=dist/'sw.js';s=sw.read_text();assert s.count('-ui114')==1;sw.write_text(s.replace('-ui114','-ui115'))
for name in ['coach-sibling-fees-v1.mjs','coach-fee-enrollment-v1.mjs']:(dist/name).write_bytes((root/name).read_bytes())
for name in expected:print(name,sha(dist/name))
