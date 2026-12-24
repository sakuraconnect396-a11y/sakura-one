"""Beta127 -> beta128: scoped record navigation and mobile-readable record cards."""
from pathlib import Path
import hashlib,sys
dist=Path(sys.argv[1])/'dist';index=dist/'index.html';sw=dist/'sw.js'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(index)=='68f8b56a5d6e1530508874ebee04ffcb6d09e5963867d72f2300d21920ff5438'
assert digest(sw)=='0ab840b45ef0226ec3746dff0499410b32a1fc59a3130dd8f33750d7b8e2f79a'
s=index.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
replace('.record-menu-help-v1{display:block;', '''#recordQuickV1{border:1px solid #ebd0dc;border-radius:14px;padding:12px;background:#fff7fa;margin:10px 0 14px;min-width:0;overflow-wrap:anywhere}
#recordQuickV1[hidden]{display:none!important}
#recordQuickV1 h2{margin:0 0 6px;font-size:1.1rem;color:#7c1843}
#recordQuickV1 .recordQuickGroupV1{border-top:1px solid #ebd0dc;padding:10px 0 2px}
#recordQuickV1 .recordQuickGroupV1 h3{font-size:.92rem;margin:0 0 8px;line-height:1.45}
#recordQuickV1 .recordQuickButtonsV1{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px}
#cloud20 #recordQuickV1 button{min-height:48px;min-width:0;width:100%;padding:9px 5px;margin:0;font-size:.9rem;line-height:1.3;font-weight:700;background:#fff;color:#84244b;border:1px solid #eac3d4;white-space:normal;overflow-wrap:anywhere}
#cloud20 #recordQuickV1 button:last-child:nth-child(odd){grid-column:1/-1}
#cloud20 #recordQuickV1 button:focus-visible{outline:3px solid #9d1b54;outline-offset:1px}
#cloud20 #member22 .family-record-link-v1{min-width:0;border:1px solid #efd8e3;border-radius:12px;background:#fff;padding:0;margin:8px 0;overflow:hidden;scroll-margin:12px}
#cloud20 #member22 .family-record-link-v1>summary{display:block;background:#fae9f1;color:#841344;font-weight:750;padding:12px;min-height:44px;box-sizing:border-box;overflow-wrap:anywhere}
#cloud20 #member22 .family-record-link-v1>summary::before{content:'▸';margin-right:7px}
#cloud20 #member22 .family-record-link-v1[open]>summary::before{content:'▾'}
#cloud20 #member22 .family-record-link-v1[open]>:not(summary){margin:8px 12px;max-width:calc(100% - 24px);min-width:0;box-sizing:border-box}
#cloud20 #member22 .family-record-link-v1>summary:focus-visible{outline:3px solid #9d1b54;outline-offset:-3px}
#cloud20 #member22 .family-record-link-v1[hidden]{display:none!important}
.record-menu-help-v1{display:block;''')
replace('</div></details><details id="development038"','</div></details><section id="recordQuickV1" hidden aria-labelledby="recordQuickTitleV1"><h2 id="recordQuickTitleV1">記録メニュー</h2><div id="recordQuickGroupsV1"></div></section><details id="development038"')
# Mark the actual existing member sections only; no change to requests, form semantics or access.
replace(" const writeDiary=appendMemberDiary40(panel,team,athlete,role,session);\n appendMemberCompetition66(panel,team,athlete,role,session);",''' const writeDiary=appendMemberDiary40(panel,team,athlete,role,session);
 const diaryDetail=panel.lastElementChild;
 markMemberRecordQuickV1(diaryDetail,'diary',team,athlete,role);
 appendMemberCompetition66(panel,team,athlete,role,session);
 markMemberRecordQuickV1(panel.lastElementChild,'competition',team,athlete,role);''')
replace("  appendRankingShareV1(panel,team,athlete,role,session);","  appendRankingShareV1(panel,team,athlete,role,session);\n  markMemberRecordQuickV1(panel.lastElementChild,'ranking',team,athlete,role);")
replace("function renderFamilyQuickV1(coach,tab){",'''function markMemberRecordQuickV1(detail,action,team,athlete,role){
 if(detail?.tagName!=='DETAILS'||!['athlete','parent'].includes(role))return;
 detail.classList.add('family-record-link-v1');
 // Keep group identity bound to the current DOM element, not a cached roster.
 // The parent's child selector replaces these elements when it changes.
 detail.recordQuickV1={action,team,athlete:athlete.id,name:athlete.name,role};
}
function renderRecordQuickV1(tab,coach){
 const box=$('recordQuickV1'),out=$('recordQuickGroupsV1');out.replaceChildren();
 box.hidden=true;
 if(tab!=='records'||!token||$('manage45').hidden)return;
 const session=token,owner=uid,revision=authRevision,membership=membershipGeneration22,coachTeam=$('team21').value;
 const active=()=>token===session&&uid===owner&&authRevision===revision&&membershipGeneration22===membership&&(!coach||$('team21').value===coachTeam)&&
  $('manage45').dataset.cloudTab==='records'&&!$('manage45').hidden;
 const teamLabel=team=>teamNotesMembership052.find(m=>m.teams?.id===team)?.teams.name||'所属チーム';
 function group(label,items){
  if(!items.length)return;
  const card=document.createElement('section');card.className='recordQuickGroupV1';
  const heading=scheduleElement037('h3',label),buttons=document.createElement('div');buttons.className='recordQuickButtonsV1';
  card.append(heading,buttons);out.append(card);
  for(const [action,name,detail,scope] of items){
   const button=scheduleButton037(name,()=>{
    if(!active()||!detail.isConnected||detail.hidden||scope&&detail.recordQuickV1!==scope)return;
    // Existing home entry focus mode is deliberately not used here;
    // the user can go back to the record menu without losing other editors.
    if(!detail.open)detail.open=true;
    const summary=detail.querySelector(':scope > summary');summary?.focus({preventScroll:true});
    detail.scrollIntoView({block:'start'});
   });button.dataset.recordQuickAction=action;buttons.append(button);
  }
 }
 if(coach){
  group('コーチ用・'+teamLabel($('team21').value),[
   ['competition','競技記録・自己ベスト',$('competition56'),null],
   ['diary','選手の練習日誌',$('diary39'),null],
   ['ranking','チームランキング',$('rankingMenuV1'),null]
  ]);
 }
 const grouped=new Map();
 for(const detail of $('member22').querySelectorAll('.family-record-link-v1')){
  const scope=detail.recordQuickV1;if(!scope||detail.hidden)continue;
  const matching=teamNotesMembership052.some(m=>m.role===scope.role&&m.teams?.id===scope.team);
  if(!matching)continue;
  const key=JSON.stringify([scope.team,scope.athlete,scope.role]);
  if(!grouped.has(key))grouped.set(key,{scope,items:[]});
  const label=scope.action==='competition'?'競技記録・自己ベスト':scope.action==='diary'?'練習日誌':scope.role==='parent'?'ランキング共有設定':'チームランキング';
  grouped.get(key).items.push([scope.action,label,detail,scope]);
 }
 for(const {scope,items} of grouped.values()){
  const order=['competition','diary','ranking'];items.sort((a,b)=>order.indexOf(a[0])-order.indexOf(b[0]));
  group((scope.role==='parent'?'保護者：':'選手：')+scope.name+' ／ '+teamLabel(scope.team),items);
 }
 box.hidden=!out.childElementCount;
}
function renderFamilyQuickV1(coach,tab){''')
replace(" updateMemberTab035($('member22'),tab);\n const notices=", " updateMemberTab035($('member22'),tab);\n renderRecordQuickV1(tab,coach);\n const notices=")
replace("  updateMemberTab035(panel,$('manage45').dataset.cloudTab);\n  if(feeWasOpen", "  updateMemberTab035(panel,$('manage45').dataset.cloudTab);\n  renderRecordQuickV1($('manage45').dataset.cloudTab,$('team21').options.length>0);\n  if(feeWasOpen")
replace("$('familyQuickV1').lastElementChild.replaceChildren();$('familyQuickV1').hidden=true;diaryRetryIds42.clear();","$('familyQuickV1').lastElementChild.replaceChildren();$('familyQuickV1').hidden=true;$('recordQuickV1').hidden=true;$('recordQuickGroupsV1').replaceChildren();diaryRetryIds42.clear();")
replace("load21();loadMenus23();loadHome45()};$('refresh21')","load21();loadMenus23();loadHome45();renderRecordQuickV1($('manage45').dataset.cloudTab,$('team21').options.length>0)};$('refresh21')")
replace('β版 0.52（更新127）','β版 0.52（更新128）')
index.write_text(s);w=sw.read_text();assert w.count('ui127')==1;sw.write_text(w.replace('ui127','ui128'))
print('candidate',digest(index),digest(sw))
