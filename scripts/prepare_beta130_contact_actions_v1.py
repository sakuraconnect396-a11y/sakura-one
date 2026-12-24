"""Beta129 -> beta130: explicit unread navigation, contact shortcuts; no push."""
from pathlib import Path
import hashlib,sys,shutil
dist=Path(sys.argv[1])/'dist';root=Path(__file__).resolve().parents[1]
index=dist/'index.html';sw=dist/'sw.js';module=dist/'chat-scoped-foreground-v1.mjs'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(index)=='fdaf0507fe608a24a2db089b67da7dadc4c9008a80f49d14578a749958811d8a'
assert digest(sw)=='50dfbd5f0ac705b78786e65653c1719db0e59f4247eb88ac1f81d42b21f9b033'
assert digest(module)=='1a6efbf89a0c2959c9dc3cd20b755f64beae594a60cd1905fb5704153bfea7d9'
s=index.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
replace('#chatIncomingAlertV1:not([hidden]){', '''#contactQuickV1{border:1px solid #edccdb;border-radius:12px;background:#fff5f9;padding:12px;margin:10px 0;min-width:0}
#contactQuickV1[hidden]{display:none!important}
#contactQuickV1 h2{margin:0 0 8px;font-size:1.05rem;color:#86204c}
#contactQuickV1>div{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px}
#cloud20 #contactQuickV1 button{min-height:48px;min-width:0;width:100%;margin:0;padding:8px 5px;font-size:.9rem;font-weight:700;line-height:1.35;background:#fff;color:#84244b;border:1px solid #edc3d4;white-space:normal;overflow-wrap:anywhere}
#cloud20 #contactQuickV1 button:first-child{grid-column:1/-1;background:#a31957;color:white}
#cloud20 #contactQuickV1 small{display:block;margin-top:3px;font-size:.78rem;font-weight:500}
#scopedChatV1 .scoped-chat-card-v1:focus{outline:3px solid #a31957;outline-offset:2px}
#scopedChatV1 .scoped-chat-card-v1{scroll-margin-top:12px}
#chatIncomingAlertV1:not([hidden]){''')
replace('<div id="tabContent49" hidden>','<div id="tabContent49" hidden><section id="contactQuickV1" aria-labelledby="contactQuickTitleV1" hidden><h2 id="contactQuickTitleV1">連絡メニュー</h2><div><button type="button" id="contactQuickChatV1">チームチャット<small id="contactQuickChatCountV1">新着の連絡を確認</small></button><button type="button" id="contactQuickNoticeV1">あなた宛ての通知</button><button type="button" id="contactQuickNotesV1">チームのお知らせ・ノート</button></div></section>')
replace('let chatUnreadGenerationV1=0,','let chatContactIntentV1=null;\nlet chatUnreadGenerationV1=0,')
replace('function clearChatUnreadV1(){\n stopChatUnreadPollingV1();','function clearChatUnreadV1(){\n chatContactIntentV1=null;stopChatUnreadPollingV1();')
replace("$('chatUnreadHomeV1').onclick=()=>{dismissChatIncomingV1();chooseCloudTab49('contact');};\n$('chatIncomingOpenV1').onclick=()=>{dismissChatIncomingV1();chooseCloudTab49('contact');};",'''function openChatContactV1(unread=true){
 if(!token||!uid)return;
 dismissChatIncomingV1();
 if($('manage45').dataset.cloudTab==='contact'&&scopedChatDisposeV1?.focusInbox){
  // Do not remount a live chat or discard an unsent draft just to focus it.
  scopedChatDisposeV1.focusInbox();return;
 }
 chatContactIntentV1={session:token,owner:uid,unread};
 if($('manage45').dataset.cloudTab!=='contact')chooseCloudTab49('contact');
}
$('chatUnreadHomeV1').onclick=()=>openChatContactV1(true);
$('chatIncomingOpenV1').onclick=()=>openChatContactV1(true);
$('contactQuickChatV1').onclick=()=>openChatContactV1(true);
function focusContactSectionV1(section){
 if(!token||$('manage45').dataset.cloudTab!=='contact'||!section||section.hidden)return;
 const heading=section.querySelector(':scope > summary,:scope > h2,:scope > h3');
 if(section.tagName==='DETAILS')section.open=true;
 if(heading){heading.tabIndex=-1;heading.focus({preventScroll:true});heading.scrollIntoView({block:'start'});}
}
$('contactQuickNoticeV1').onclick=()=>focusContactSectionV1($('notices48'));
$('contactQuickNotesV1').onclick=()=>focusContactSectionV1($('teamNotes052'));''')
replace(" scopedChatDisposeV1=mount(panel,{request,getSession:()=>token,getMemberships:()=>teamNotesMembership052,pending:scopedChatRetryV1,onUnreadChange:refreshChatUnreadV1});"," const intent=chatContactIntentV1;chatContactIntentV1=null;\n scopedChatDisposeV1=mount(panel,{request,getSession:()=>token,getMemberships:()=>teamNotesMembership052,pending:scopedChatRetryV1,onUnreadChange:refreshChatUnreadV1,initialUnread:live&&intent?.session===session&&intent.owner===uid&&intent.unread===true});\n if(live&&intent?.session===session&&intent.owner===uid&&!intent.unread)requestAnimationFrame(()=>{if(revision===scopedChatRevisionV1&&session===token&&panel.isConnected)focusContactSectionV1(panel);});")
replace("function updateHomeChatStatusV1(count){","function updateHomeChatStatusV1(count){\n const status=$('contactQuickChatCountV1');if(status)status.textContent=Number.isInteger(count)&&count>=0?(count?'未読チャット '+(count>=1000?'1,000件以上':count+'件'):'未読チャットなし'):'新着の連絡を確認';")
replace("()=>{dismissChatIncomingV1();openTab('contact','contactTab49');}","()=>openChatContactV1(Number.isInteger(chatUnreadBaselineV1)&&chatUnreadBaselineV1>0)")
replace(" if(tab==='contact'){extra.prepend(noticeJump,notices);notices.open=true;", " $('contactQuickV1').hidden=tab!=='contact'||!token;\n if(tab!=='contact')chatContactIntentV1=null;\n if(tab==='contact'){extra.prepend($('contactQuickV1'),noticeJump,notices);$('contactQuickNotesV1').hidden=!noticeJump.hidden;if(!noticeJump.hidden)$('contactQuickV1').lastElementChild.append(noticeJump);notices.open=true;")
replace("$('familyQuickV1').lastElementChild.replaceChildren();$('familyQuickV1').hidden=true;","$('familyQuickV1').lastElementChild.replaceChildren();$('familyQuickV1').hidden=true;$('contactQuickV1').hidden=true;$('contactQuickChatCountV1').textContent='新着の連絡を確認';")
replace('β版 0.52（更新129）','β版 0.52（更新130）')
index.write_text(s);w=sw.read_text();assert w.count('ui129')==1;sw.write_text(w.replace('ui129','ui130'));shutil.copyfile(root/module.name,module)
print('candidate',digest(index),digest(sw),digest(module))
