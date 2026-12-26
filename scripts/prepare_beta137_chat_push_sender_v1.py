"""Exact beta136 -> sender-driven beta137 candidate. Publish after real DB gates.
No network calls, no production target. Keep actual beta136 foreground/roster."""
from pathlib import Path
import hashlib,sys,subprocess,shutil
root=Path(__file__).resolve().parents[1];checkout=Path(sys.argv[1]);dist=checkout/'dist'
p=dist/'chat-scoped-foreground-v1.mjs';assert hashlib.sha256(p.read_bytes()).hexdigest()=='2d13d42d9639175d749a9431c5ff62a6d30bbea6d3752c3a76d8f719b932a3bd'
subprocess.run([sys.executable,str(root/'scripts/prepare_beta137_chat_push_v1.py'),str(checkout)],check=True)
s=p.read_text()
def replace(a,b,count=1):
 global s
 assert s.count(a)==count,(a,s.count(a));s=s.replace(a,b)
replace('pending=new Map(),onUnreadChange=()=>{},initialUnread=false}){','pending=new Map(),onUnreadChange=()=>{},initialUnread=false,onConfirmed=null}){')
needle=' function clearAttempt(key,attempt){if(pending.get(key)===attempt){pending.delete(key);notifyControls();showPending();}}'
replace(needle," function wakeConfirmed(attempt){if(getSession()!==session||typeof onConfirmed!=='function')return;try{void Promise.resolve(onConfirmed(attempt.team,attempt.id)).catch(()=>{});}catch{/* Sending is already confirmed. */}}\n"+needle)
replace('if(confirmed===true){pending.delete(key);','if(confirmed===true){wakeConfirmed(attempt);pending.delete(key);')
replace('if(sent===true){if(pending.get(key)===attempt)','if(sent===true){wakeConfirmed(attempt);if(pending.get(key)===attempt)')
replace('if(result===true)clearAttempt(key,attempt);','if(result===true){wakeConfirmed(attempt);clearAttempt(key,attempt);}')
replace('if(sent===true)clearAttempt(key,attempt);','if(sent===true){wakeConfirmed(attempt);clearAttempt(key,attempt);}',2)
p.write_text(s)
p=dist/'index.html';s=p.read_text()
replace('<div id="chatPushSettingsV1"></div></details>','<div id="chatPushSetupV1"></div><div id="chatPushSettingsV1"></div></details>')
replace("$('chatPushSettingsV1').replaceChildren();$('chatPushPanelV1').open=false;", "$('chatPushSetupV1').replaceChildren();$('chatPushSettingsV1').replaceChildren();$('chatPushPanelV1').open=false;")
replace("const {mountChatPushSettings}=await import('./chat-push-settings-v1.mjs');","const [{mountChatPushSettings},{mountChatPushSenderSetup}]=await Promise.all([import('./chat-push-settings-v1.mjs'),import('./chat-push-sender-setup-v1.mjs')]);")
replace("chatPushDisposeV1=mountChatPushSettings($('chatPushSettingsV1'),{", "const cleanSetup=mountChatPushSenderSetup($('chatPushSetupV1'),{request,getSession:()=>token,getMemberships:()=>teamNotesMembership052});\n  const cleanDevice=mountChatPushSettings($('chatPushSettingsV1'),{")
replace("onDevice:endpoint=>{if(session===token&&revision===authRevision)chatPushDeviceV1=endpoint;}\n  });", "onDevice:endpoint=>{if(session===token&&revision===authRevision)chatPushDeviceV1=endpoint;}\n  });\n  chatPushDisposeV1=()=>{cleanSetup();cleanDevice();};")
replace("scopedChatDisposeV1=mount(panel,{request,getSession:()=>token,getMemberships:()=>teamNotesMembership052,pending:scopedChatRetryV1,onUnreadChange:refreshChatUnreadV1,initialUnread:live&&intent?.session===session&&intent.owner===uid&&intent.unread===true});", """let onConfirmed=null;
 if(live){const {createChatPushConfirmedWake}=await import('./chat-push-sender-trigger-v1.mjs');
  if(revision!==scopedChatRevisionV1||session!==token||!panel.isConnected)return;
  onConfirmed=createChatPushConfirmedWake({request,getSession:()=>token,enabled:true,
   checkReady:async team=>(await request('/rest/v1/rpc/chat_push_sender_state_v1',{method:'POST',body:JSON.stringify({p_team:team})}))==='ready'});
 }
 scopedChatDisposeV1=mount(panel,{request,getSession:()=>token,getMemberships:()=>teamNotesMembership052,pending:scopedChatRetryV1,onUnreadChange:refreshChatUnreadV1,initialUnread:live&&intent?.session===session&&intent.owner===uid&&intent.unread===true,onConfirmed});""")
replace('#chatPushSettingsV1 p{', '#chatPushSetupV1:not(:empty){border-bottom:1px solid #e6dbe1;padding-bottom:12px;margin-bottom:12px}\n#chatPushSetupV1 h4{margin:6px 0;color:#841b48}\n#chatPushSetupV1 p,#chatPushSettingsV1 p{')
p.write_text(s)
for name in ['chat-push-sender-trigger-v1.mjs','chat-push-sender-setup-v1.mjs']:
 shutil.copyfile(root/name,dist/name)
