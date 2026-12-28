"""Apply the diary return-to-records fix to exact, connected beta113.
No network or database calls. Do not revert fee or ranking activation.
"""
from pathlib import Path
import hashlib,sys

dist=Path(sys.argv[1]).resolve()/'dist'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
p,sw=dist/'index.html',dist/'sw.js'
assert sha(p)=='fbf0306d3d4375653434a926a154bd680e149f1ee81b7f45c95e07712162af5d'
assert sha(sw)=='ecb79237cd9543f1d733a56b46d62d11d1f656b8ac9ec615b10d5ff8923a8930'
for name,digest in {
    'ranking-share-v1.mjs':'5686e0614fc538babb831d49005ffe2ee687e3633a726aacbe6907582eb3ceee',
    'coach-fee-enrollment-v1.mjs':'67b3a9947aa1fa70c6e4a395fa2723ede4ee119e38dd2ec58952aedb6ed25d69',
    'coach-sibling-fees-v1.mjs':'0830d54a2077ef78e39fe177b4f47255bee4d947c9f0f99f3c4ad8d86179f718'
}.items():assert sha(dist/name)==digest,name
old="""  detail.hidden=tab!==(schedule?'schedule':'records')||detail.hasAttribute('data-team-fee039')&&teamSettings039.get(detail.dataset.teamFee039)?.show_fees===false;
  if(detail.hidden)clearParentView035.get(detail)?.();"""
new="""  const wasHidden=detail.hidden;
  detail.hidden=tab!==(schedule?'schedule':'records')||detail.hasAttribute('data-team-fee039')&&teamSettings039.get(detail.dataset.teamFee039)?.show_fees===false;
  if(detail.hidden)clearParentView035.get(detail)?.();
  // The calendar moves the diary editor into its own panel and opens the
  // hidden diary details. Returning to Records does not fire another toggle.
  else if(wasHidden&&detail.open)detail.writer89?.reload();"""
s=p.read_text();assert s.count(old)==1;s=s.replace(old,new)
assert s.count('SAKURA ONE · β版 0.52（更新113）')==1
p.write_text(s.replace('SAKURA ONE · β版 0.52（更新113）','SAKURA ONE · β版 0.52（更新114）'))
s=sw.read_text();assert s.count('-ui113')==1;sw.write_text(s.replace('-ui113','-ui114'))
print(sha(p),sha(sw))
