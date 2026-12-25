"""Beta177 -> 178: route notification taps through the existing unread inbox."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1]);s=p.read_text()
assert hashlib.sha256(p.read_bytes()).hexdigest()=='c35878476e29435421621c769cf8c09b0ad9573635399443d3bbe6889f88d3a6'
def rep(old,new):
 global s
 assert s.count(old)==1,old[:80]
 s=s.replace(old,new)
rep('（更新177）','（更新178）')
rep("if(teamNotesMembership052.length&&!signupInvite34&&cloudUserNavigation49===navigation)showCloudTab49('contact');", "if(teamNotesMembership052.length&&!signupInvite34&&cloudUserNavigation49===navigation)openChatContactV1(true);")
rep(" const intent=chatContactIntentV1;chatContactIntentV1=null;\n let onConfirmed=null;", " let onConfirmed=null;")
rep(" scopedChatDisposeV1=mount(panel,{request,getSession:()=>token,getMemberships:()=>teamNotesMembership052", " // Read the most recent intent only after all asynchronous imports resolve.\n const intent=chatContactIntentV1;chatContactIntentV1=null;\n scopedChatDisposeV1=mount(panel,{request,getSession:()=>token,getMemberships:()=>teamNotesMembership052")
rep("navigator.serviceWorker?.addEventListener('message',event=>{\n if(event.source!==navigator.serviceWorker.controller||event.data?.kind!=='sakura-chat-open'||Object.keys(event.data).length!==1)return;\n if(token&&teamNotesMembership052.length)openChatContactV1(true);\n else if(!token)history.replaceState(null,'',location.pathname+location.search+'#notices');\n});", """// Cold starts and notification taps while membership is being loaded use the
// same generic navigation hint. No recipient, message ID or content is stored.
if(location.hash==='#notices'&&!$('status20').textContent)$('status20').textContent='連絡を確認するにはログインしてください。';
navigator.serviceWorker?.addEventListener('message',event=>{
 const controller=navigator.serviceWorker.controller;
 if(!controller||event.source!==controller||event.data?.kind!=='sakura-chat-open'||Object.keys(event.data).length!==1)return;
 if(token&&$('status20').dataset.authReady==='true'&&teamNotesMembership052.length)openChatContactV1(true);
 else if(!token||$('login20').querySelector('button[type=submit]').disabled){
  history.replaceState(null,'',location.pathname+location.search+'#notices');
  if(!token&&!$('login20').querySelector('button[type=submit]').disabled)$('status20').textContent='連絡を確認するにはログインしてください。';
 }
});""")
rep("  signupInvite34=null;\n  reset();\n  void clearDeviceNotices48(revision);", "  signupInvite34=null;\n  if(location.hash==='#notices')history.replaceState(null,'',location.pathname+location.search);\n  reset();\n  void clearDeviceNotices48(revision);")
p.write_text(s)
