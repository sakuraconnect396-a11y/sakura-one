"""Exact beta Site126 / app125 home-only UX update. No API/write changes."""
from pathlib import Path
import hashlib,sys
dist=Path(sys.argv[1])/'dist'
index=dist/'index.html';sw=dist/'sw.js'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(index)=='464efc7d2d8f130f2ef600975d7768c4af44c480864b47390ac1759dc681d9f6'
assert digest(sw)=='86ff48debbfe7b91c5624a2409d042c3aa900681d9695ed15fe9520c051da1dd'
s=index.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
replace('#familyQuickV1 button::after{content:', '''#familyQuickV1 .homeQuickCopyV1{display:grid;gap:3px;flex:1;min-width:0;line-height:1.3}
#familyQuickV1 .homeQuickCopyV1 small{font-size:.78rem;font-weight:500;line-height:1.45;overflow-wrap:anywhere}
#familyQuickV1 .homeQuickCopyV1 small[data-tone=attention]{font-weight:700;color:#a20c42}
#familyQuickV1 button.primary .homeQuickCopyV1 small[data-tone]{color:white}
#familyQuickV1 .homeQuickIconV1{flex:0 0 1.35em;text-align:center;font-size:1.25rem}
#home45:has(#familyQuickV1:not([hidden]) [data-home-action=contact]) #chatUnreadHomeV1{display:none}
#familyQuickV1 button::after{content:''')
replace('id="familyQuickTitleV1">よく使うメニュー','id="familyQuickTitleV1">今日・よく使うメニュー')
start=s.index('function renderFamilyQuickV1(coach,tab){')
end=s.index('\nfunction showHome45(manage)',start)
s=s[:start]+'''function updateHomeQuickStatusV1(action,text,tone='neutral'){
 const status=$('familyQuickV1').querySelector('[data-home-status="'+action+'"]');
 if(!status||$('home45').hidden||!token)return;
 status.textContent=text;status.dataset.tone=tone;
}
function updateHomeChatStatusV1(count){
 if(!Number.isInteger(count)||count<0){updateHomeQuickStatusV1('contact','新着の連絡を確認');return;}
 updateHomeQuickStatusV1('contact',count===0?'未読チャットなし':'未読チャット '+(count>=1000?'1,000件以上':count+'件'),count?'attention':'neutral');
}
function renderFamilyQuickV1(coach,tab){
 const section=$('familyQuickV1'),group=section.lastElementChild;
 const roles=new Set(teamNotesMembership052.map(row=>row.role));
 const athlete=roles.has('athlete'),parent=roles.has('parent');
 section.hidden=(!coach&&!athlete&&!parent)||tab!=='home';
 group.replaceChildren();
 if(section.hidden)return;
 const members=$('member22');
 if(parent&&!coach&&!athlete&&members.querySelector('[data-parent-access-v1]')&&!members.querySelector('[data-parent-athlete]')){
  appendParentAccessHelpV1(group,token);
  return;
 }
 const session=token,owner=uid;
 const active=()=>!!session&&token===session&&uid===owner&&!section.hidden&&!$('home45').hidden;
 function add(action,label,description,icon,run,primary=false){
  const button=document.createElement('button');button.type='button';button.className=primary?'primary':'soft';
  button.dataset.homeAction=action;button.setAttribute('aria-label',label);
  const mark=scheduleElement037('span',icon);mark.className='homeQuickIconV1';mark.setAttribute('aria-hidden','true');
  const content=document.createElement('span');content.className='homeQuickCopyV1';
  const title=scheduleElement037('span',label),hint=scheduleElement037('small',description);
  hint.id='homeQuickHintV1-'+action;hint.dataset.homeStatus=action;
  button.setAttribute('aria-describedby',hint.id);content.append(title,hint);button.append(mark,content);
  button.onclick=()=>{if(active())run();};
  group.append(button);return button;
 }
 const openTab=(view,target)=>{chooseCloudTab49(view);$(target).focus();};
 const contact=()=>{
  add('contact','チームからの連絡','新着の連絡を確認','✉',()=>{dismissChatIncomingV1();openTab('contact','contactTab49');});
  if(chatUnreadOwnerV1?.session===session&&chatUnreadOwnerV1?.owner===owner)updateHomeChatStatusV1(chatUnreadBaselineV1);
 };
 const best=(label,primary=false)=>add('best',label,coach||athlete?'競技記録・自己ベスト':'お子さんの競技記録','★',()=>{
  chooseCloudTab49('records');
  const panel=$('development038');
  $('manage45').dataset.entry95='best';
  panel.open=true;panel.querySelector('.nav95 button')?.click();
  panel.querySelector('summary').focus({preventScroll:true});panel.scrollIntoView({block:'start'});
 },primary);
 if(coach){
  add('attendance','出欠管理','練習・大会の出欠を確認','▦',()=>{
   openTab('schedule','scheduleTab49');const panel=$('events46');
   requestAnimationFrame(()=>{if(token===session&&!panel.hidden&&$('manage45').dataset.cloudTab==='schedule'){const heading=panel.querySelector('h2');if(heading){heading.tabIndex=-1;heading.focus({preventScroll:true});heading.scrollIntoView({block:'start'});}}});
  },true);
  best('自己ベストを入力');contact();return;
 }
 const attendance=(primary=false)=>add('attendance','練習・大会の出欠','参加予定・欠席連絡・振替','▦',()=>openTab('schedule','scheduleTab49'),primary);
 const diary=(isAthlete)=>add('diary',isAthlete?'練習日誌':'お子さんの練習日誌',isAthlete?'今日の記録を確認中…':'共有された日誌を確認','✎',()=>{
  chooseCloudTab49('records');$('recordsTab49').focus();
  const all=[...$('member22').querySelectorAll('.family-diary-v1')];
  const entry=isAthlete?all.find(d=>d.dataset.homeDiaryOwnerV1==='athlete'):all.find(d=>d.closest('[data-parent-athlete]'));
  if(entry){$('manage45').dataset.entry95='diary';entry.open=true;entry.scrollIntoView({block:'start'});}
 },isAthlete);
 if(athlete){
  diary(true);attendance();
  add('race','大会予定を登録','出場予定・目標を登録','▦',()=>{
   const panel=$('seasonSchedule037');panel.dataset.race119='1';chooseCloudTab49('schedule');
   panel.querySelector('[data-practice-schedule]')?.dispatchEvent(new Event('race119'));
  });
  best('自己ベストを入力');contact();
  // A mixed athlete/guardian account may still access its separate guardian
  // record section, but never sees a fee shortcut in the athlete home.
  return;
 }
 attendance(true);
 if(parent&&[...members.querySelectorAll('[data-team-fee039]')].some(el=>teamSettings039.get(el.dataset.teamFee039)?.show_fees!==false)){
  add('fees','月謝の確認','今月の請求・お支払い状況','¥',()=>{
   chooseCloudTab49('records');
   const fee=[...members.querySelectorAll('[data-team-fee039]')].find(el=>!el.hidden);
   if(!fee){$('recordsTab49').focus();return;}
   fee.open=true;fee.firstElementChild.focus({preventScroll:true});fee.scrollIntoView({block:'start'});
  });
 }
 diary(false);best('お子さんの自己ベストを確認');contact();
}'''+s[end:]
replace(" $('contactTab49').removeAttribute('aria-label');\n}"," $('contactTab49').removeAttribute('aria-label');\n updateHomeChatStatusV1(null);\n}")
replace("  if(count===0){hideChatUnreadV1();dismissChatIncomingV1();return;}","  if(count===0){hideChatUnreadV1();updateHomeChatStatusV1(0);dismissChatIncomingV1();return;}")
replace("  $('chatUnreadHomeV1').hidden=false;","  $('chatUnreadHomeV1').hidden=false;updateHomeChatStatusV1(count);")
replace("section.className='diary036 family-diary-v1';","section.className='diary036 family-diary-v1';\n  if(role==='athlete'&&athlete.user_id===uid)section.dataset.homeDiaryOwnerV1='athlete';")
replace("section.logSource93={team,id:athlete.id,name:athlete.name};","section.logSource93={team,id:athlete.id,name:athlete.name,own:role==='athlete'&&athlete.user_id===uid};")
replace(" const sources=team?[]:[...$('member22').querySelectorAll('.family-diary-v1')].map(el=>el.logSource93).filter(Boolean);"," const sources=team?[]:[...$('member22').querySelectorAll('.family-diary-v1')].map(el=>el.logSource93).filter(Boolean);\n const todayMonth=first===today.slice(0,7)+'-01',ownSources=sources.some(src=>src.own);\n if(!todayMonth)updateHomeQuickStatusV1('diary','今日の日誌を開く');\n else if(ownSources)updateHomeQuickStatusV1('diary','今日の記録を確認中…');\n else updateHomeQuickStatusV1('diary','自分の日誌を確認');")
replace("return {training_date:row.log_date,practice:true,diary:true,detail:[src.name","return {training_date:row.log_date,practice:true,diary:true,ownDiary:src.own,detail:[src.name")
replace(" })).then(groups=>groups.flat()).catch(()=>null);\n const profiles=coach103?", """ })).then(groups=>groups.flat()).catch(()=>null);
 // Reuse the existing scoped monthly diary response. No new read, and never
 // derive an athlete's status from a parent's shared diary or another month.
 if(todayMonth&&ownSources)sessions.then(rows=>{
  if(!valid())return;
  if(!rows){updateHomeQuickStatusV1('diary','今日の記録を取得できませんでした');return;}
  const count=rows.filter(r=>r.ownDiary&&r.training_date===today).length;
  updateHomeQuickStatusV1('diary',count?'今日の記録 '+count+'件':'今日の記録はまだありません');
 });
 const profiles=coach103?""")
replace("$('homeMenus45').replaceChildren();diaryRetryIds42.clear();","$('homeMenus45').replaceChildren();$('familyQuickV1').lastElementChild.replaceChildren();$('familyQuickV1').hidden=true;diaryRetryIds42.clear();")
replace('β版 0.52（更新125）','β版 0.52（更新127）')
index.write_text(s);w=sw.read_text();assert w.count('ui125')==1;sw.write_text(w.replace('ui125','ui127'))
print('candidate',digest(index),digest(sw))
