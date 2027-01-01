"""Review only: retain explicit viewed-chat IDs past the server's 30-ID limit."""
import hashlib,sys
from pathlib import Path
root=Path(sys.argv[1]);index=root/'index.html';module=root/'chat-scoped-foreground-ux369.mjs';dest=root/'chat-scoped-foreground-ux384.mjs'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if digest(index)!='3bf66f1393d0a9c95ae76cb713b462069b20bd3367c1623b08380592e38d1c3b' or digest(module)!='1bc2acd1b5acc2664f7c3d50147741aee660e829fa034213d7440e3f88546c22' or dest.exists():
 raise ValueError('Unexpected UX383 baseline')
def patch(s,old,new):
 if s.count(old)!=1:raise ValueError('Ambiguous chat view queue anchor')
 return s.replace(old,new,1)
s=patch(index.read_text(),"import('./chat-scoped-foreground-ux369.mjs')","import('./chat-scoped-foreground-ux384.mjs')")
m=patch(module.read_text(),"""   const ids=[...viewed307].filter(id=>{const item=readControls.get(id);return item?.visible&&item.unread&&item.card.isConnected;}).slice(0,30);
   viewed307.clear();
   if(ids.length)void markRead(ids);""","""   // Consume at most the allowed batch. Explicit views queued during a
   // delayed receipt can span multiple loaded pages; keep the remainder
   // until the existing readback confirms this batch and drains again.
   const ids=[];
   for(const id of viewed307){
    const item=readControls.get(id);
    if(!item?.visible||!item.unread||!item.card.isConnected){viewed307.delete(id);continue;}
    if(ids.length<30){ids.push(id);viewed307.delete(id);}
   }
   if(ids.length)void markRead(ids);""")
dest.write_text(m);index.write_text(s)
print(digest(index),digest(dest))
