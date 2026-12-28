"""Exact beta121 -> beta122. Only link unread chat / count UI, preserve image/fee/ranking."""
from pathlib import Path
import hashlib,sys
root=Path(__file__).resolve().parent.parent;dist=Path(sys.argv[1]).resolve()/'dist'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for f,d in {
'index.html':'1d18df1093e4881f15c622663a6ee6e6994f9cdb3a1b0834e5076c4ca2281e64',
'sw.js':'b10a4456be47b34287df96bc2d013bedf127324b48f14bf919b19340e7e62cde',
'team-notes-052.js':'fa33c1e23f7a94c8163770619e5af776ff215c910b6bdadd3313396082af8063',
'note-images-edge-v1.js':'94c9b62938ce98c9a10456959be3c7fd43151dfd69414b7221cafbbc2d24dae0',
'note-image-edge-client-v1.js':'9c12fbd3c223d2958f7bcdde73b00fb2c7857072137ca6c19e3d3201b413e4f8',
'chat-scoped-settings-v1.mjs':'cccfd9bac9c706ec5b5bb7f73c8d26c904918c0510fae59fcbe68b12b79dd1ed',
'coach-sibling-fees-v1.mjs':'9785fbb8fd6702d536483316f55036f4750f7b6045bbc84bfb7caf6d449ed87d',
'coach-fee-enrollment-v1.mjs':'0d7a3d794ed0fe6770523647ad8d2d6ecdd5178d98ab06f411e08bbd42f32819',
'ranking-share-v1.mjs':'5686e0614fc538babb831d49005ffe2ee687e3633a726aacbe6907582eb3ceee'
}.items():assert h(dist/f)==d,f
p=dist/'index.html';s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
replace('id="contactTab49"><span aria-hidden="true">✉</span>連絡</button>','id="contactTab49"><span aria-hidden="true">✉</span>連絡<span id="chatUnreadBadgeV1" hidden aria-hidden="true"></span></button>')
replace('</section><details id="notices48">','</section><button type="button" id="chatUnreadHomeV1" class="soft" hidden style="min-height:44px;width:100%"></button><details id="notices48">')
replace("async function openScopedChatRehearsalV1(){","""let chatUnreadGenerationV1=0;
function clearChatUnreadV1(){
 ++chatUnreadGenerationV1;
 $('chatUnreadBadgeV1').hidden=true;$('chatUnreadHomeV1').hidden=true;
 $('chatUnreadBadgeV1').textContent='';$('chatUnreadHomeV1').textContent='';
 $('contactTab49').removeAttribute('aria-label');
}
async function refreshChatUnreadV1(){
 clearChatUnreadV1();
 if(!scopedChatLiveEnabledV1()||!token)return;
 const session=token,owner=uid,generation=chatUnreadGenerationV1;
 const current=()=>generation===chatUnreadGenerationV1&&token===session&&uid===owner;
 const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),12000);
 try{
  const count=await request('/rest/v1/rpc/get_chat_unread_total_v1',{method:'POST',body:'{}',signal:controller.signal});
  if(!current())return;
  if(!Number.isInteger(count)||count<0||count>1000||count===0)return;
  const text=count===1000?'1,000件以上':count+'件';
  $('chatUnreadBadgeV1').textContent=count>99?'99+':String(count);$('chatUnreadBadgeV1').hidden=false;
  $('contactTab49').setAttribute('aria-label','連絡（未読'+text+'）');
  $('chatUnreadHomeV1').textContent='未読のチームチャット '+text+' を確認';
  $('chatUnreadHomeV1').hidden=false;
 }catch{/* Unknown is never presented as zero. The chat refresh can try again. */}
 finally{clearTimeout(timer);}
}
$('chatUnreadHomeV1').onclick=()=>chooseCloudTab49('contact');
document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible')refreshChatUnreadV1();});
async function openScopedChatRehearsalV1(){""")
replace("import('./chat-scoped-settings-v1.mjs')","import('./chat-scoped-unread-v1.mjs')")
replace('getMemberships:()=>teamNotesMembership052,pending:scopedChatRetryV1});','getMemberships:()=>teamNotesMembership052,pending:scopedChatRetryV1,onUnreadChange:refreshChatUnreadV1});')
replace('function reset(){rankingSharePendingV1','function reset(){clearChatUnreadV1();rankingSharePendingV1')
replace("if(tab==='contact'){openScopedChatRehearsalV1();openBetaChatV1();}","refreshChatUnreadV1();if(tab==='contact'){openScopedChatRehearsalV1();openBetaChatV1();}")
replace('</head>',"""<style>
#contactTab49{position:relative}
#chatUnreadBadgeV1:not([hidden]){display:inline-flex;align-items:center;justify-content:center;position:absolute;top:2px;right:3px;background:#a90d50;color:white;min-width:18px;padding:2px 4px;border-radius:999px;font-size:11px;font-weight:bold;line-height:1.2}
.scoped-unread-label-v1:not([hidden]){display:inline-block;background:#a90d50;color:#fff;padding:.15rem .45rem;border-radius:.5rem;margin-bottom:6px;font-size:.85em}
</style></head>""")
replace('更新121','更新122');p.write_text(s)
sw=dist/'sw.js';t=sw.read_text();assert t.count('-ui121')==1;sw.write_text(t.replace('-ui121','-ui122'))
f=dist/'chat-scoped-unread-v1.mjs';f.write_bytes((root/f.name).read_bytes())
for f in ['index.html','sw.js','chat-scoped-unread-v1.mjs']:print(f,h(dist/f))
