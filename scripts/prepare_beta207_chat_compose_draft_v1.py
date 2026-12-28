"""β206 -> β207: preserve only unsent coach body, never a prior destination."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1]);p=root/'index.html';old=root/'chat-scoped-foreground-206.mjs'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='d355b28133dd446e9745ddfb32616d7be111ab68d6dedef0757b5dbf1e66df63'
assert hashlib.sha256(old.read_bytes()).hexdigest()=='46103da938a299df30737cd5a53abe2fded8cfa1646d045b285749119640e691'
s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
rep('（更新206）','（更新207）')
rep("let scopedReplyDrafts206=new Map();","let scopedReplyDrafts206=new Map(),scopedComposeDrafts207=new Map();")
rep("scopedReplyDrafts206=new Map();closeBetaChatV1();","scopedReplyDrafts206=new Map();scopedComposeDrafts207=new Map();closeBetaChatV1();")
rep("import('./chat-scoped-foreground-206.mjs')","import('./chat-scoped-foreground-207.mjs')")
rep("replyDrafts206:scopedReplyDrafts206,onUnreadChange:","replyDrafts206:scopedReplyDrafts206,composeDrafts207:scopedComposeDrafts207,onUnreadChange:")
p.write_text(s)
s=old.read_text()
rep("replyDrafts206=new Map(),onUnreadChange=", "replyDrafts206=new Map(),composeDrafts207=new Map(),onUnreadChange=")
rep(" const denied206=err=>err?.isAccessError||err?.code==='42501';", """ const denied206=err=>err?.isAccessError||err?.code==='42501';
 for(const team of composeDrafts207.keys())if(roleFor(team)!=='coach')composeDrafts207.delete(team);""")
rep("  const scopeDrafts206=()=>", """  let revokeComposeView207=()=>{};
  function revokeCompose207(){if(role==='coach'){composeDrafts207.delete(team);revokeComposeView207();}}
  const scopeDrafts206=()=>""")
rep("    if(denied206(err))clearScopedDrafts206();\n    const retry=", "    if(denied206(err)){clearScopedDrafts206();revokeCompose207();}\n    const retry=")
rep("if(denied206(err))clearScopedDrafts206('reply');if(role==='coach')", "if(denied206(err)){clearScopedDrafts206('reply');revokeCompose207();}if(role==='coach')")
rep("      if(denied206(err))clearScopedDrafts206();\n      const retry=", "      if(denied206(err)){clearScopedDrafts206();revokeCompose207();}\n      const retry=")
rep("if(visible()){if(denied206(err))clearScopedDrafts206();draftInfo206.hidden", "if(visible()){if(denied206(err)){clearScopedDrafts206();revokeCompose207();}draftInfo206.hidden")
rep("   message.oninput=controls;\n   verify.onclick=", """   // Restore text only. An old scope/recipient/permission checkbox or stamp
   // must never become the next message's destination after navigation.
   const restored207=composeDrafts207.get(team);
   if(bodyValid((restored207?.body||'').trim())){
    message.value=restored207.body;compose.open=true;
    result.textContent='入力途中の連絡文を戻しました。送信先とグループ返信の設定を選び直し、宛先を確認してください。';
   }
   message.oninput=()=>{
    if(current()&&!busy){
     if(bodyValid(message.value.trim()))composeDrafts207.set(team,{body:message.value});
     else composeDrafts207.delete(team);
    }
    controls();
   };
   revokeComposeView207=()=>{
    message.value='';scope.value='';target.replaceChildren(option('','選択してください'));
    targetLabel.hidden=target.hidden=moreTargets.hidden=allowLabel.hidden=true;allow.checked=false;
    clearAudience();result.textContent='チームの利用権限を確認できないため、未送信の連絡文は表示していません。';
   };
   verify.onclick=""")
rep("""    busy=true;controls();result.textContent='送信中…';
    try{""","""    const marker207={body:'',attempt:attempt.id};composeDrafts207.set(team,marker207);busy=true;controls();result.textContent='送信中…';
    try{""")
rep("""     if(err?.code==='40001')clearAttempt(key,attempt);
     if(!current())return;
     if(err?.code==='40001'){clearAudience();result.textContent='宛先が変わったため送信していません。""","""     if(err?.code==='40001'){
      clearAttempt(key,attempt);
      if(getSession()===session&&roleFor(team)==='coach'&&composeDrafts207.get(team)===marker207&&bodyValid(body))composeDrafts207.set(team,{body});
     }
     if(!current())return;
     if(err?.code==='40001'){clearAudience();result.textContent='宛先が変わったため送信していません。""")
rep("""    }finally{settleAttempt(key,attempt);if(current()){busy=false;controls();}}
   };
   form.className='scoped-chat-compose-v1';""","""    }finally{if(composeDrafts207.get(team)===marker207)composeDrafts207.delete(team);settleAttempt(key,attempt);if(current()){busy=false;controls();}}
   };
   form.className='scoped-chat-compose-v1';""")
(root/'chat-scoped-foreground-207.mjs').write_text(s)
