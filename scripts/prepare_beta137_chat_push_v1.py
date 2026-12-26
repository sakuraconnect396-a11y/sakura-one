"""Local exact beta136 base push UI/SW candidate. Publish only after actual
DB/Edge/scheduler/crypto gates are satisfied. No backend calls by script."""
from pathlib import Path
import hashlib,sys,shutil
root=Path(__file__).resolve().parents[1];dist=Path(sys.argv[1])/'dist'
for file,digest in {'index.html':'a5c8499db3e3772ef1203ace934ec4a0b274c6b08c00543a1a1012534a0a9899','sw.js':'4a7b521ad2e2b4cdd13662e1a64e623bcb80847c76a89cd2aec8c89c9bd45af0','parent-inbox-v1.mjs':'f8e5f5d1b5de2813747f462a9b16c148d699b9f203461dd4b7b2a0b700a6f238','chat-scoped-foreground-v1.mjs':'2d13d42d9639175d749a9431c5ff62a6d30bbea6d3752c3a76d8f719b932a3bd','chat-recipient-roster-v1.mjs':'c868a141d04a1a549c923ee998dba3fce22b8deb9ce4bfaa3e8b156b67a44070'}.items():
 assert hashlib.sha256((dist/file).read_bytes()).hexdigest()==digest,file
p=dist/'index.html';s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
replace('function reset(){diaryOpenIntent136=null;','function reset(){closeChatPushV1();chatPushDeviceV1=null;diaryOpenIntent136=null;')
replace(" const notices=$('notices48'),noticeJump=$('parentTeamNoticeJumpV1');",""" const notices=$('notices48'),noticeJump=$('parentTeamNoticeJumpV1');
 const push=$('chatPushPanelV1');push.hidden=tab!=='contact'||!token;
 if(tab==='contact'&&token){extra.prepend(push);mountChatPushV1();}else closeChatPushV1();""")
# mount after notice prepend, place below notices and jump, before other body.
replace("if(tab==='contact'){extra.prepend($('contactQuickV1'),noticeJump,notices);", "if(tab==='contact'){extra.prepend($('contactQuickV1'),noticeJump,notices,push);")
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
 if(token&&teamNotesMembership052.length)openChatContactV1(true);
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
replace('更新136','更新137')
p.write_text(s)
p=dist/'sw.js';s=p.read_text();assert s.count('ui136')==1;s=s.replace('ui136','ui137')
p.write_text(s+'\n'+(root/'drafts/chat-push-service-worker-v1.js').read_text())
shutil.copyfile(root/'drafts/chat-push-settings-v1.mjs',dist/'chat-push-settings-v1.mjs')
