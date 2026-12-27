"""β265: prioritize existing home shortcuts without changing permissions or attendance."""
from pathlib import Path
import sys,hashlib
d=Path(sys.argv[1]);p=d/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='23d33d3baec0f985f480c0e7af671c13aeca5a47e5cfca0c0eaf8350b5e9e33e'
x=p.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a[:100],x.count(a))
 x=x.replace(a,b)
# Existing visual style, larger room for labels; expand multi-choice pickers across whole grid.
rep('</style><style id="locationAdmin164Style">', '''</style><style id="homePriority266Style">
#cloud20 #familyQuickV1 > [role=group] > button[data-home-action]{min-width:0;width:100%;text-align:left;gap:8px;padding:9px 10px;white-space:normal;overflow-wrap:anywhere}
#familyQuickV1 > [role=group] > :not([data-home-action]){grid-column:1/-1}
#familyQuickV1 .homeQuickCopyV1 small{font-size:.82rem;line-height:1.4}
@media(min-width:380px){
 #cloud20 #familyQuickV1 > [role=group]{grid-template-columns:repeat(auto-fit,minmax(min(100%,8.5rem),1fr));align-items:stretch}
 #cloud20 #familyQuickV1 > [role=group] > button[data-home-action]{min-height:76px;align-items:flex-start;font-size:1rem}
 #familyQuickV1 > [role=group] > button[data-home-action]::after{content:none}
 #familyQuickV1 > [role=group] > button[data-home-action] .homeQuickIconV1{flex-basis:1.15em;line-height:1.3}
 #familyQuickV1 .homeQuickIconV1 svg{width:1.15em;height:1.15em;display:block}
}
#homeMenus45 .home-today-heading266{font-size:1rem;color:#841b48;margin:10px 0 6px;overflow-wrap:anywhere}
</style><style id="locationAdmin164Style">''')
rep("  const mark=scheduleElement037('span',icon);mark.className='homeQuickIconV1';mark.setAttribute('aria-hidden','true');", """  const mark=scheduleElement037('span',icon);mark.className='homeQuickIconV1';mark.setAttribute('aria-hidden','true');
  const navId={attendance:'scheduleTab49',menu:'recordsTab49',diary:'recordsTab49','coach-diary':'recordsTab49',athletes:'adminTab51',race:'scheduleTab49',contact:'contactTab49'}[action];
  const svg=navId&&$(navId).querySelector('.nav-icon247 svg');
  if(svg)mark.replaceChildren(svg.cloneNode(true));""")
rep("  const title=scheduleElement037('span',label),hint=scheduleElement037('small',description);", """  // Compact visible wording while the more descriptive accessible names stay.
  const short={best:'自己ベスト',contact:'連絡',race:'大会予定',goal:athlete?'目標・大会':'目標・成長',attendance:coach?'出欠管理':'出欠',diary:'練習日誌','coach-diary':'練習日誌'}[action]||label;
  const title=scheduleElement037('span',short),hint=scheduleElement037('small',description);""")
rep(""" const openTab=(view,target)=>{chooseCloudTab49(view);$(target).focus();};
 const contact=()=>{""",""" const openTab=(view,target)=>{chooseCloudTab49(view);$(target).focus();};
 // Only route to already-existing, authorized sections. No new API or writes.
 function openSection266(tab,id,expand=false){
  const revision=authRevision,generation=membershipGeneration22;
  chooseCloudTab49(tab);
  const valid=()=>session===token&&owner===uid&&revision===authRevision&&generation===membershipGeneration22&&$('manage45').dataset.cloudTab===tab;
  if(!valid())return;
  const panel=$(id);if(!panel||panel.hidden)return;
  if(expand&&panel.tagName==='DETAILS')panel.open=true;
  if(id==='development038'){
   // Existing team/child selectors and permissions remain authoritative.
   // If already open in another mode, select its existing goal-mode button.
   panel.querySelector('.nav95 button:nth-child(2)')?.click();
  }
  requestAnimationFrame(()=>{
   if(!valid()||panel.hidden||!panel.isConnected)return;
   const heading=panel.querySelector(':scope > summary,:scope > h2,:scope > h3')||panel;
   heading.tabIndex=-1;heading.focus({preventScroll:true});panel.scrollIntoView({block:'start'});
  });
 }
 const goal=()=>add('goal',athlete?'目標・大会':'お子さんの目標・成長',athlete?'目標記録・達成率':'達成率・育成記録','◎',()=>openSection266('records','development038',true));
 const contact=()=>{""")
rep("""  },true);
  best('自己ベストを入力');contact();return;
 }""","""  },true);
  add('menu','練習メニュー','今日のメニュー・月間管理','▤',()=>{
   chooseCloudTab49('schedule');
   if(session===token&&owner===uid&&$('manage45').dataset.cloudTab==='schedule'&&coachOwnTeam136($('team21').value))openMenuList99(trainingToday039());
  });
  add('coach-diary','選手の練習日誌','内容・感想・訂正','✎',()=>openSection266('records','diary39',true));
  add('athletes','選手管理','在籍・所属・招待','♟',()=>openSection266('admin','athleteFilters30'));
  best('自己ベストを入力');contact();return;
 }""")
rep("""  diary(true);attendance();
  add('race','大会予定を登録','出場予定・目標を登録','▦',openHomeRace202);
  best(athleteBestTargets203(true).length?'自己ベストを入力':'自己ベストを確認');contact();missingGuides194();""","""  diary(true);attendance();
  best(athleteBestTargets203(true).length?'自己ベストを入力':'自己ベストを確認');goal();
  add('race','大会予定を登録','出場予定・目標を登録','▦',openHomeRace202);
  contact();missingGuides194();""")
rep(" diary(false);best('お子さんの自己ベストを確認');contact();missingGuides194();"," goal();diary(false);best('お子さんの自己ベストを確認');contact();missingGuides194();")
rep("const attendance=(primary=false)=>add('attendance','練習・大会の出欠','参加予定・欠席連絡・振替'", "const attendance=(primary=false)=>add('attendance','練習・大会の出欠',primary?'活動予定・欠席・振替':'参加予定・欠席・振替'")
rep("coach||athlete?'競技記録・自己ベスト':'お子さんの競技記録'", "coach||athlete?'競技記録を登録・確認':'お子さんの競技記録'")
# Athlete-only current month, same entries exactly once, today's plan before diary;
# keep month navigation/partial failure behavior intact. No new queries.
rep(""" const rows=(Array.isArray(published)?published:[]).filter(homeAllowed).concat((Array.isArray(practices)?practices:[]).filter(r=>homeAllowed(r.event)),diaries.rows).sort((a,b)=>a.training_date.localeCompare(b.training_date));""",""" const todayFirst266=!coach103&&ownSources&&todayMonth;
 const rows=(Array.isArray(published)?published:[]).filter(homeAllowed).concat((Array.isArray(practices)?practices:[]).filter(r=>homeAllowed(r.event)),diaries.rows).sort((a,b)=>(todayFirst266?Number(b.training_date===today)-Number(a.training_date===today):0)||a.training_date.localeCompare(b.training_date));""")
rep(""" for(const row of rows){const item=document.createElement('details');item.className='homeDay52';""",""" if(todayFirst266&&rows.length){
  const header=scheduleElement037('h3','今日の練習・日誌');header.className='home-today-heading266';menus.append(header);
  if(!rows.some(r=>r.training_date===today)&&!missingHomeSources224.length)menus.append(scheduleElement037('p','今日の公開済み予定・記録はありません。'));
 }
 let otherHeading266=false;
 for(const row of rows){if(todayFirst266&&row.training_date!==today&&!otherHeading266){otherHeading266=true;const h=scheduleElement037('h3','その他の日付');h.className='home-today-heading266';menus.append(h);}
  const item=document.createElement('details');item.className='homeDay52';""")
rep('更新265','更新266')
p.write_text(x)
