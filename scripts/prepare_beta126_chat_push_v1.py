"""Local exact beta125 recipient-roster base push UI/SW candidate. Publish only after actual
DB/Edge/scheduler/crypto gates are satisfied. No backend calls by script."""
from pathlib import Path
import hashlib,sys,shutil
root=Path(__file__).resolve().parents[1];dist=Path(sys.argv[1])/'dist'
for file,digest in {'index.html':'464efc7d2d8f130f2ef600975d7768c4af44c480864b47390ac1759dc681d9f6','sw.js':'86ff48debbfe7b91c5624a2409d042c3aa900681d9695ed15fe9520c051da1dd','parent-inbox-v1.mjs':'f8e5f5d1b5de2813747f462a9b16c148d699b9f203461dd4b7b2a0b700a6f238','chat-scoped-foreground-v1.mjs':'1a6efbf89a0c2959c9dc3cd20b755f64beae594a60cd1905fb5704153bfea7d9','chat-recipient-roster-v1.mjs':'c868a141d04a1a549c923ee998dba3fce22b8deb9ce4bfaa3e8b156b67a44070'}.items():
 assert hashlib.sha256((dist/file).read_bytes()).hexdigest()==digest,file
p=dist/'index.html';s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
replace('function reset(){clearChatUnreadV1();','function reset(){closeChatPushV1();chatPushDeviceV1=null;clearChatUnreadV1();')
replace(" const notices=$('notices48'),noticeJump=$('parentTeamNoticeJumpV1');",""" const notices=$('notices48'),noticeJump=$('parentTeamNoticeJumpV1');
 const push=$('chatPushPanelV1');push.hidden=tab!=='contact'||!token;
 if(tab==='contact'&&token){extra.prepend(push);mountChatPushV1();}else closeChatPushV1();""")
# mount after notice prepend, place below notices and jump, before other body.
replace("if(tab==='contact'){extra.prepend(noticeJump,notices);", "if(tab==='contact'){extra.prepend(noticeJump,notices,push);")
replace('<div id="noticeList48" role="status"></div></details>', '<div id="noticeList48" role="status"></div></details><details id="chatPushPanelV1" hidden><summary>チャット通知の設定</summary><div id="chatPushSettingsV1"></div></details>')
replace('let noticeGeneration48=0;',"""let chatPushMountGenerationV1=0,chatPushDisposeV1=null,chatPushMountSessionV1=null,chatPushDeviceV1=null;
function closeChatPushV1(){
 ++chatPushMountGenerationV1;chatPushDisposeV1?.();chatPushDisposeV1=null;chatPushMountSessionV1=null;
 $('chatPushSettingsV1').replaceChildren();$('chatPushPanelV1').open=false;
}
async function mountChatPushV1(){
 if(!token||!$('chatPushPanelV1').open||$('manage45').dataset.cloudTab!=='contact')return;
 if(chatPushMountSessionV1===token)return;
 closeChatPushV1();$('chatPushPanelV1').open=true;
 const session=token,revision=authRevision,generation=++chatPushMountGenerationV1;
 chatPushMountSessionV1=session;
 try{
  const {mountChatPushSettings}=await import('./chat-push-settings-v1.mjs');
  if(generation!==chatPushMountGenerationV1||session!==token||revision!==authRevision||$('manage45').dataset.cloudTab!=='contact'||!$('chatPushPanelV1').open)return;
  chatPushDisposeV1=mountChatPushSettings($('chatPushSettingsV1'),{
   request,getSession:()=>token,
   onDevice:endpoint=>{if(session===token&&revision===authRevision)chatPushDeviceV1=endpoint;}
  });
 }catch{
  if(generation===chatPushMountGenerationV1&&session===token){
   chatPushMountSessionV1=null;$('chatPushSettingsV1').textContent='通知設定を確認できません。閉じて開き直してください。';
  }
 }
}
$('chatPushPanelV1').ontoggle=()=>{if($('chatPushPanelV1').open)mountChatPushV1();else closeChatPushV1();};
navigator.serviceWorker?.addEventListener('message',event=>{
 if(event.source!==navigator.serviceWorker.controller||event.data?.kind!=='sakura-chat-open'||Object.keys(event.data).length!==1)return;
 if(token&&teamNotesMembership052.length)chooseCloudTab49('contact');
 else if(!token)history.replaceState(null,'',location.pathname+location.search+'#notices');
});
let noticeGeneration48=0;""")
# Capture an already-known endpoint in memory only, send one disable using the
# old session before reset. If it fails, normal logout/session revocation and
# existing scoped browser cleanup remain the independent safety net.
replace("  const remote=request('/auth/v1/logout?scope=local',{method:'POST'});","""  if(chatPushDeviceV1){
    const endpoint=chatPushDeviceV1;
    const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),3000);
    void request('/rest/v1/rpc/chat_push_device_v1',{method:'POST',body:JSON.stringify({action:'disable',p_endpoint:endpoint}),signal:controller.signal}).catch(()=>{}).finally(()=>clearTimeout(timer));
  }
  const remote=request('/auth/v1/logout?scope=local',{method:'POST'});""")
replace('</head>','''<style>
#chatPushPanelV1{border:1px solid #e6dbe1;border-radius:14px;padding:12px;background:white;margin:8px 0}
#chatPushPanelV1>summary{font-size:1rem;font-weight:700;color:#841b48;min-height:44px;padding:8px 0}
#chatPushSettingsV1 p{overflow-wrap:anywhere;margin:6px 0;line-height:1.5;font-size:.9rem}
.chat-push-actions-v1{display:grid;gap:8px}
.chat-push-actions-v1 button{min-height:44px;font-size:.95rem;white-space:normal;margin:0}
.chat-push-actions-v1 button:disabled{opacity:.65}
</style></head>''')
replace('更新125','更新126')
p.write_text(s)
p=dist/'sw.js';s=p.read_text();assert s.count('ui125')==1;s=s.replace('ui125','ui126')
p.write_text(s+'\n'+(root/'drafts/chat-push-service-worker-v1.js').read_text())
shutil.copyfile(root/'drafts/chat-push-settings-v1.mjs',dist/'chat-push-settings-v1.mjs')
