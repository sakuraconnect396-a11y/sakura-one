"""β216 -> β217: a newer password reset supersedes a displayed form."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1]);p=root/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='446415fa031016c245c87fa358ec11d4a39bebfa801c56da45b91c5a65c29508'
s=p.read_text().replace('（更新216）','（更新217）')
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
rep(" const storeKey='sakura.beta.recovery.pkce',lifetime=60*60*1000;",
""" const storeKey='sakura.beta.recovery.pkce',lifetime=60*60*1000;
 // The generation marker is only the public PKCE challenge, not a verifier,
 // account identifier, callback code, or access credential.
 const generationKey217='sakura.beta.recovery.generation';""")
rep(" let access='',revision=0;\n function clear(){\n  revision++;access='';",
""" let access='',revision=0,accessGeneration217=null;
 function clear(){
  revision++;access='';accessGeneration217=null;""")
rep(" window.addEventListener('pagehide',clear);",
""" window.addEventListener('pagehide',clear);
 function superseded217(){
  clear();message.textContent='新しい再設定手続きがあるか、保存状態を確認できません。最新のメールを開くか、このブラウザから再設定メールを送信してください。';
 }
 function sameRecovery217(){
  try{return localStorage.getItem(generationKey217)===accessGeneration217&&localStorage.getItem(storeKey)===null;}
  catch{return false;}
 }
 window.addEventListener('storage',event=>{
  if(!access)return;
  if(event.key===null||(event.key===generationKey217&&event.newValue!==accessGeneration217)||(event.key===storeKey&&event.newValue!==null))superseded217();
 });""")
rep("   localStorage.setItem(storeKey,JSON.stringify({verifier,owner,until:Date.now()+lifetime}));",
"""   localStorage.setItem(generationKey217,challenge);
   localStorage.setItem(storeKey,JSON.stringify({verifier,owner,until:Date.now()+lifetime}));""")
rep("  if(!access||token||button.disabled)return;\n  button.disabled=true;const rev=revision;",
"""  if(!access||token||button.disabled)return;
  // Recheck at the explicit submit as storage events can arrive late.
  if(!sameRecovery217()){superseded217();return;}
  button.disabled=true;const rev=revision;""")
rep("   const pendingRaw=localStorage.getItem(storeKey),pending=JSON.parse(pendingRaw);\n   if(!pending||!(pending.until>Date.now())||!pending.verifier)throw Error();",
"""   const pendingRaw=localStorage.getItem(storeKey),pending=JSON.parse(pendingRaw),generation217=localStorage.getItem(generationKey217);
   if(!pending||!(pending.until>Date.now())||!pending.verifier)throw Error();
   // Existing requests from before β217 may have no marker. When it exists,
   // require it to be the challenge of this exact pending verifier.
   if(generation217!==null&&await digest(pending.verifier)!==generation217)throw Error();
   if(rev!==revision||token)return;
   if(localStorage.getItem(storeKey)!==pendingRaw||localStorage.getItem(generationKey217)!==generation217)throw Error();""")
rep("   if(localStorage.getItem(storeKey)!==pendingRaw){",
"   if(localStorage.getItem(storeKey)!==pendingRaw||localStorage.getItem(generationKey217)!==generation217){")
rep("   access=session.access_token;change.hidden=false;message.textContent='新しいパスワードを入力してください。';",
"""   accessGeneration217=generation217;access=session.access_token;
   if(!sameRecovery217()){superseded217();return;}
   change.hidden=false;message.textContent='新しいパスワードを入力してください。';""")
rep("email_not_confirmed:'確認メールのリンクを開いてからログインしてください。',",
    "email_not_confirmed:'確認メールのリンクを開いてからログインしてください。メールが見つからない場合は、迷惑メールフォルダと登録したアドレスを確認し、それでも届かないときはコーチにご相談ください。',")
rep("      : '確認メールのリンクを開いてから、登録したメールアドレスとパスワードでログインしてください。';",
    "      : '確認メールのリンクを開いてから、登録したメールアドレスとパスワードでログインしてください。メールが見つからない場合は、迷惑メールフォルダと入力したアドレスを確認してください。登録済みの方はログイン、パスワードを忘れた場合は再設定へ進んでください。';")
p.write_text(s)
