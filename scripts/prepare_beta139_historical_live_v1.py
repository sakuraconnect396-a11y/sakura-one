"""Candidate from exact beta138. Do not publish until historical guarded DB is verified."""
from pathlib import Path
import hashlib,sys
root=Path(__file__).resolve().parents[1];dist=Path(sys.argv[1])/'dist'
for f,d in {'index.html':'18dec81ec3158a093230fe78adc393e834edd25c2cc0477680797e61461d52e7','sw.js':'47e897aa6075d1b0065a2d91d04fce280911f4db6e8a7eed88efd3fc2615b579','chat-push-settings-v1.mjs':'06a28cd50d1fef013aea40fb972f321f82d5b00616d9285e9bd29d2bd117d221','chat-scoped-foreground-v1.mjs':'c61800a9846667dfa33e8c85b004422b6ed5ff6ed62286968e14271149466d99'}.items():
 assert hashlib.sha256((dist/f).read_bytes()).hexdigest()==d,f
p=dist/'index.html';s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
replace('<span class="rank-menu-help-v1">公開の準備中</span></summary><p>公開同意の管理と権限検証が完了するまで表示を停止しています。</p></details>', '<span class="rank-menu-help-v1">公式記録・公開設定</span></summary><div></div></details>')
replace('<section id="recordQuickV1" hidden', '<details id="historicalMember139" class="item" hidden><summary><span class="record-menu-name-v1">チーム歴代記録・公開許可</span><span class="record-menu-help-v1">同意した記録だけを掲載</span></summary><div></div></details><details id="historicalFormer139" class="item" hidden><summary>卒業・退会後の歴代記録の公開取消</summary><div></div></details><section id="recordQuickV1" hidden')
replace('function reset(){closeChatPushV1();','function reset(){closeHistorical139();closeChatPushV1();')
replace('function showCloudTab49(tab){','function showCloudTab49(tab){\n closeHistorical139();')
replace('renderRecordQuickV1(tab,coach);\n showDiaryComments133',"""renderRecordQuickV1(tab,coach);
 $('historicalMember139').hidden=tab!=='records'||!token||!teamNotesMembership052.some(m=>['athlete','parent'].includes(m.role));
 $('historicalFormer139').hidden=tab!=='manage'||!token;
 showDiaryComments133""")
replace("async function membership22(){\n const generation=", "async function membership22(){\n closeHistorical139();\n const generation=")
replace("$('team21').onchange=()=>{clearRankingShareCoachV1();","$('team21').onchange=()=>{closeHistorical139();clearRankingShareCoachV1();")
replace("let rankingSharePendingV1=new Map();", """let rankingSharePendingV1=new Map();
const historicalPanels139=new Map();
function closeHistorical139(){
 for(const close of historicalPanels139.values())close();
}
function bindHistorical139(detail,kind,tab){
 const body=detail.lastElementChild;
 let dispose=null,generation=0;
 const clear=()=>{generation++;dispose?.();dispose=null;detail.open=false;body.replaceChildren();};
 historicalPanels139.set(detail,clear);
 detail.addEventListener('toggle',async()=>{
  const turn=++generation;dispose?.();dispose=null;body.replaceChildren();
  if(!detail.open||detail.hidden||!token||$('manage45').dataset.cloudTab!==tab)return;
  const session=token,revision=authRevision,membership=membershipGeneration22,owner=uid,selected=$('team21').value;
  const permitted=()=>kind==='ranking'?teamNotesMembership052.filter(m=>m.role==='coach'&&m.teams?.id===selected):
    kind==='former'?[]:teamNotesMembership052.filter(m=>['athlete','parent'].includes(m.role));
  const current=()=>turn===generation&&detail.isConnected&&detail.open&&!detail.hidden&&session===token&&revision===authRevision&&membership===membershipGeneration22&&owner===uid&&$('manage45').dataset.cloudTab===tab&&(kind!=='ranking'||selected===$('team21').value&&permitted().length>0);
  if(!current())return;
  // Keep new endpoints inaccessible from an obsolete role/view even during an asynchronous mount.
  const scopedRequest=(path,opts)=>{if(!current())throw Error('Inactive historical scope');return request(path,opts);};
  body.textContent='読み込み中…';
  try{
   const {mountHistoricalRecordsV1}=await import('./historical-records-v139.mjs');
   if(current())dispose=mountHistoricalRecordsV1(body,{request:scopedRequest,getSession:()=>current()?session:null,getMemberships:permitted,kind});
  }catch{if(current())body.textContent='歴代記録を確認できません。開き直してお試しください。';}
 });
}
bindHistorical139($('historicalRanking68'),'ranking','records');
bindHistorical139($('historicalMember139'),'all','records');
bindHistorical139($('historicalFormer139'),'former','manage');""")
# Place member history just after the existing record menu; no duplicate coach ranking.
replace("$('historicalMember139').hidden=tab!=='records'", "$('recordQuickV1').after($('historicalMember139'));\n $('historicalMember139').hidden=tab!=='records'")
replace('</head>','<link rel="stylesheet" href="./historical-records-v1.css"></head>')
replace('更新138','更新139')
p.write_text(s)
# Separate version-specific wrapper avoids modifying the existing fictional demo or
# serving inconsistent cached source. Former-only limits all reads to revocation.
module=(root/'historical-records-v1.mjs').read_text()
module=module.replace("const unique=new Map(memberships().map(m=>[m.teams.id,m.teams.name]));", "const unique=new Map((kind==='former'?[]:memberships()).map(m=>[m.teams.id,m.teams.name]));")
module=module.replace("root.replaceChildren(el('h2','チーム歴代記録'));", "root.replaceChildren(el('h2',kind==='former'?'以前の公開許可':'チーム歴代記録'));")
module=module.replace("if(kind!=='ranking')loadFormer();","if(kind==='former')loadFormer();")
# Non-former live views must not query former identities until user opens former panel.
module=module.replace("if(kind!=='ranking')root.append(former);","if(kind==='former')root.append(former);")
(dist/'historical-records-v139.mjs').write_text(module)
