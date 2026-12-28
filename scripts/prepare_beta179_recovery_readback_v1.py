"""Beta178 -> 179: a delayed password recovery exchange must not remove a newer verifier."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1]);s=p.read_text()
assert hashlib.sha256(p.read_bytes()).hexdigest()=='ed510b23393b99b27afd6dd70b19903a836d6ed7eaa133ac3f12aa2b70f8dad5'
def rep(old,new):
 global s
 assert s.count(old)==1,old[:80]
 s=s.replace(old,new)
rep('（更新178）','（更新179）')
rep("   const pending=JSON.parse(localStorage.getItem(storeKey));\n   if(!pending||!(pending.until>Date.now())||!pending.verifier)throw Error();", "   const pendingRaw=localStorage.getItem(storeKey),pending=JSON.parse(pendingRaw);\n   if(!pending||!(pending.until>Date.now())||!pending.verifier)throw Error();")
rep("   if(rev!==revision||token)return;\n   localStorage.removeItem(storeKey);\n   access=session.access_token;", """   if(rev!==revision||token)return;
   // Another tab may have requested a new reset while this exchange waited.
   // Only consume the very verifier used for this exchange. Never delete the
   // newer request or expose a password form for a superseded callback.
   if(localStorage.getItem(storeKey)!==pendingRaw){
    clear();message.textContent='リンクを確認できません。新しい再設定手続きがある場合は、最新のメールを開いてください。';return;
   }
   if(!(pending.until>Date.now()))throw Error();
   localStorage.removeItem(storeKey);
   access=session.access_token;""")
p.write_text(s)
