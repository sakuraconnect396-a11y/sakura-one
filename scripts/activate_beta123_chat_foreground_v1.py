"""Exact beta122 -> beta123. Foreground chat alert, no permission or push claim."""
from pathlib import Path
import hashlib,sys
root=Path(__file__).resolve().parent.parent
dist=Path(sys.argv[1]).resolve()/'dist'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for f,d in {
 'index.html':'5f4a39597123edd38d02014693ebc52d17911c82fc083964c5a2f532ad73127a',
 'sw.js':'47d556ed6ff2d686bd55b0120d6fb97eea3f834e0edce27517e36cd2db6006ed',
 'chat-scoped-unread-v1.mjs':'6b8445a0caa6814f91ee72f50ce39979f5fa3305a5664ddf2ad0a9edc8ccfa60',
 'team-notes-052.js':'fa33c1e23f7a94c8163770619e5af776ff215c910b6bdadd3313396082af8063',
 'note-images-edge-v1.js':'94c9b62938ce98c9a10456959be3c7fd43151dfd69414b7221cafbbc2d24dae0',
 'note-image-edge-client-v1.js':'9c12fbd3c223d2958f7bcdde73b00fb2c7857072137ca6c19e3d3201b413e4f8',
 'coach-fee-enrollment-v1.mjs':'0d7a3d794ed0fe6770523647ad8d2d6ecdd5178d98ab06f411e08bbd42f32819',
 'coach-sibling-fees-v1.mjs':'9785fbb8fd6702d536483316f55036f4750f7b6045bbc84bfb7caf6d449ed87d',
 'ranking-share-v1.mjs':'5686e0614fc538babb831d49005ffe2ee687e3633a726aacbe6907582eb3ceee'
}.items():assert h(dist/f)==d,f
p=dist/'index.html';s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
replace('<div id="account20" hidden><nav','''<div id="account20" hidden><aside id="chatIncomingAlertV1" hidden aria-label="新着チャット通知"><div role="status" aria-live="polite" id="chatIncomingTextV1"></div><div class="chat-incoming-actions-v1"><button type="button" id="chatIncomingOpenV1">連絡を確認</button><button type="button" id="chatIncomingDismissV1" class="soft">閉じる</button></div></aside><nav''')
start=s.index('let chatUnreadGenerationV1=0;')
end=s.index('async function openScopedChatRehearsalV1(){',start)
s=s[:start]+'''let chatUnreadGenerationV1=0,chatUnreadTimerV1=null,chatUnreadControllerV1=null,chatUnreadBaselineV1=null,chatUnreadOwnerV1=null;
function dismissChatIncomingV1(){
 $('chatIncomingAlertV1').hidden=true;$('chatIncomingTextV1').textContent='';
}
function stopChatUnreadPollingV1(){
 ++chatUnreadGenerationV1;
 clearTimeout(chatUnreadTimerV1);chatUnreadTimerV1=null;
 chatUnreadControllerV1?.abort();chatUnreadControllerV1=null;
}
function hideChatUnreadV1(){
 $('chatUnreadBadgeV1').hidden=true;$('chatUnreadHomeV1').hidden=true;
 $('chatUnreadBadgeV1').textContent='';$('chatUnreadHomeV1').textContent='';
 $('contactTab49').removeAttribute('aria-label');
}
function clearChatUnreadV1(){
 stopChatUnreadPollingV1();hideChatUnreadV1();dismissChatIncomingV1();
 chatUnreadBaselineV1=null;chatUnreadOwnerV1=null;
}
async function refreshChatUnreadV1(){
 stopChatUnreadPollingV1();
 if(!scopedChatLiveEnabledV1()||!token||!uid){clearChatUnreadV1();return;}
 if(document.visibilityState!=='visible')return;
 const session=token,owner=uid,generation=chatUnreadGenerationV1;
 if(chatUnreadOwnerV1?.session!==session||chatUnreadOwnerV1?.owner!==owner){
  chatUnreadOwnerV1={session,owner};chatUnreadBaselineV1=null;hideChatUnreadV1();dismissChatIncomingV1();
 }
 const current=()=>generation===chatUnreadGenerationV1&&token===session&&uid===owner&&document.visibilityState==='visible';
 const controller=new AbortController();chatUnreadControllerV1=controller;
 const timeout=setTimeout(()=>controller.abort(),12000);
 let delay=30000;
 try{
  const count=await request('/rest/v1/rpc/get_chat_unread_total_v1',{method:'POST',body:'{}',signal:controller.signal});
  if(!current())return;
  if(!Number.isInteger(count)||count<0||count>1000)throw Error('Invalid unread count');
  const previous=chatUnreadBaselineV1;chatUnreadBaselineV1=count;
  if(count===0){hideChatUnreadV1();dismissChatIncomingV1();return;}
  const text=count===1000?'1,000件以上':count+'件';
  $('chatUnreadBadgeV1').textContent=count>99?'99+':String(count);$('chatUnreadBadgeV1').hidden=false;
  $('contactTab49').setAttribute('aria-label','連絡（未読'+text+'）');
  $('chatUnreadHomeV1').textContent='未読のチームチャット '+text+' を確認';
  $('chatUnreadHomeV1').hidden=false;
  if(previous!==null&&count<previous)dismissChatIncomingV1();
  if(previous!==null&&count>previous){
   $('chatIncomingTextV1').textContent='新着チャットがあります（未読 '+text+'）';
   $('chatIncomingAlertV1').hidden=false;
  }
 }catch{
  if(current()){hideChatUnreadV1();dismissChatIncomingV1();chatUnreadBaselineV1=null;delay=60000;}
 }
 finally{
  clearTimeout(timeout);
  if(current()){
   chatUnreadControllerV1=null;
   chatUnreadTimerV1=setTimeout(refreshChatUnreadV1,delay);
  }
 }
}
$('chatUnreadHomeV1').onclick=()=>{dismissChatIncomingV1();chooseCloudTab49('contact');};
$('chatIncomingOpenV1').onclick=()=>{dismissChatIncomingV1();chooseCloudTab49('contact');};
$('chatIncomingDismissV1').onclick=dismissChatIncomingV1;
document.addEventListener('visibilitychange',()=>{
 if(document.visibilityState==='visible')refreshChatUnreadV1();
 else stopChatUnreadPollingV1();
});
window.addEventListener('pagehide',stopChatUnreadPollingV1);
window.addEventListener('pageshow',()=>{if(document.visibilityState==='visible')refreshChatUnreadV1();});
window.addEventListener('online',()=>{if(document.visibilityState==='visible')refreshChatUnreadV1();});
'''+s[end:]
replace('</head>','''<style>
#chatIncomingAlertV1:not([hidden]){position:fixed;z-index:202;top:calc(env(safe-area-inset-top,0px) + 10px);left:12px;right:12px;max-width:420px;margin:auto;padding:14px;background:white;border:2px solid #a90d50;border-radius:16px;box-shadow:0 8px 25px #4a153d33;color:#82133f;font-size:1rem}
#chatIncomingTextV1{font-weight:bold;margin-bottom:8px;overflow-wrap:anywhere}
.chat-incoming-actions-v1{display:flex;gap:8px;flex-wrap:wrap}
.chat-incoming-actions-v1 button{min-height:44px;flex:1 1 110px}
</style></head>''')
replace('更新122','更新123')
p.write_text(s)
# Preserve exact preview count as source of truth and explain account linkage.
p=dist/'chat-scoped-unread-v1.mjs';s=p.read_text()
a="info.textContent='宛先：'+scopesV1[args.p_scope]+(args.p_subject?' ／ '+target.selectedOptions[0].textContent:'')+' ／ '+result.count+'人';"
b=a+"\n     info.textContent+='（受信できるアカウント数。登録・招待の紐付けが済んでいない選手や保護者は含みません。ログイン中かどうかは関係ありません。）';"
assert s.count(a)==1;s=s.replace(a,b)
a="if(result.count===0){info.textContent='送信できる相手がいません。';return;}"
b="if(result.count===0){info.textContent='受信できるアカウントがありません。招待コードによるチーム参加状況を確認してください。';return;}"
assert s.count(a)==1;s=s.replace(a,b)
new=dist/'chat-scoped-foreground-v1.mjs';new.write_text(s)
p=dist/'index.html';s=p.read_text();assert s.count("import('./chat-scoped-unread-v1.mjs')")==1;p.write_text(s.replace("import('./chat-scoped-unread-v1.mjs')","import('./chat-scoped-foreground-v1.mjs')"))
sw=dist/'sw.js';t=sw.read_text();assert t.count('-ui122')==1;sw.write_text(t.replace('-ui122','-ui123'))
for f in ['index.html','sw.js','chat-scoped-foreground-v1.mjs']:print(f,h(dist/f))
