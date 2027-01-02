"""Review only: preserve confirmed group-reply result across disclosure toggles."""
import hashlib,sys
from pathlib import Path
root=Path(sys.argv[1]);index=root/'index.html';module=root/'chat-scoped-foreground-307.mjs';dest=root/'chat-scoped-foreground-ux369.mjs'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if digest(index)!='fc719c00f0d81bb016077a3978d1788790579345d857dfe68ba61167a0a2db8c' or digest(module)!='f6942565d092baea1d5b44c662617244cc62b44e9d270b0aa980ffea53240133' or dest.exists():
 raise ValueError('Unexpected UX368 baseline')
def patch(s,old,new):
 if s.count(old)!=1:raise ValueError('Ambiguous group reply anchor')
 return s.replace(old,new,1)
s=patch(index.read_text(),"import('./chat-scoped-foreground-307.mjs')","import('./chat-scoped-foreground-ux369.mjs')")
m=module.read_text()
m=patch(m,"""       const turn=revision;
       draft206.clear();busy=true;controls();feedback.textContent='送信中…';""","""       // Closing the reply disclosure invalidates the audience preview, not
       // an already submitted reply. Its editor stays locked until settlement.
       const submittedCardUx369=()=>current()&&card.isConnected;
       draft206.clear();busy=true;controls();feedback.textContent='送信中…';""")
m=patch(m,"""        if(!alive()||turn!==revision)return;
        if(sent!==true)throw Error('Unconfirmed group reply');""","""        if(!submittedCardUx369())return;
        if(sent!==true)throw Error('Unconfirmed group reply');""")
m=patch(m,"""        if(!alive()||turn!==revision)return;
        if(err?.code==='40001'){audience=null;feedback.textContent='グループの宛先が変わりました。送信前に再確認してください。';}""","""        if(!submittedCardUx369())return;
        if(err?.code==='40001'){audience=null;feedback.textContent='グループの宛先が変わりました。送信前に再確認してください。';}""")
dest.write_text(m);index.write_text(s)
print(digest(index),digest(dest))
