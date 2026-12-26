"""Beta135 -> beta136: one coach dashboard, shared authoritative attendance and action shortcuts."""
import hashlib,sys
from pathlib import Path
d=Path(sys.argv[1])/'dist';i=d/'index.html';w=d/'sw.js'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(i)=='9339dd50be941caf7296bd9d8314c14838ce40be11a81af078d72ec0c5836272'
assert sha(w)=='c0da414551a84e080eff1cb0510b40ada78c5cd84056be1610897bb6e2a9e7ee'
s=i.read_text()
def r(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
# Lift the existing home attendance implementation intact into a single shared renderer.
start=s.index(' async function loadAttendance(){',s.index('async function loadHome45(){'))
end=s.index('\n function showRetry(target,message,label,run){',start)
attendance=s[start:end]
attendance=attendance.replace(' async function loadAttendance(){','async function renderCoachAttendance136(box,team,today,baseCurrent,dashboardOnly=false){\n let localVersion=0;\n async function loadAttendance(){\n const generation=++coachAttendanceSequence136,local=++localVersion,current=()=>baseCurrent()&&local===localVersion&&box?.isConnected;')
attendance=attendance.replace('const horizon=shiftDay039(today,30);','const horizon=dashboardOnly?today:shiftDay039(today,30);')
attendance=attendance.replace("results.append(scheduleElement037('p',scope.value?'この拠点には今後31日間の出欠予定・欠席連絡がありません。':'今後31日間の出欠予定・欠席連絡がありません。'));","results.append(scheduleElement037('p',dashboardOnly?'今日の出欠対象予定・欠席連絡はありません。':scope.value?'この拠点には今後31日間の出欠予定・欠席連絡がありません。':'今後31日間の出欠予定・欠席連絡がありません。'));")
attendance=attendance.replace("results.append(scheduleElement037('small','出欠対象の予定は今日から31日分を表示します。'));","results.append(scheduleElement037('small',dashboardOnly?'今日の出欠対象を表示しています。':'出欠対象の予定は今日から31日分を表示します。'));")
attendance=attendance.replace("catch{if(current())showRetry(box,'出欠を取得できませんでした。','出欠を再取得',loadAttendance);}","catch{if(current()){const retry=scheduleButton037('出欠を再取得',loadAttendance);box.replaceChildren(scheduleElement037('p','出欠を取得できませんでした。'),retry);}}")
attendance+="\n return loadAttendance();\n}\n"
s=s[:start]+" async function loadAttendance(){if(box)await renderCoachAttendance136(box,team,today,current);}"+s[end:]
r('let homeMonth51=null;', 'let coachAttendanceSequence136=0;\n'+attendance+'\nlet homeMonth51=null;')
# Keep one dashboard, place daily tools above existing analytics.
r('<section id="dashboard51" hidden><p id="dashboardCounts51"','<section id="coachDaily136" hidden aria-labelledby="coachDailyTitle136"></section><section id="dashboard51" hidden><p id="dashboardCounts51"')
r('function clearStaffPanel040(){staffPanelAllowed040=false;','function clearStaffPanel040(){clearCoachDaily136();staffPanelAllowed040=false;')
r("if($('staffDashboard040').hidden){$('dashboard51').hidden=true;","if($('staffDashboard040').hidden){clearCoachDaily136();$('dashboard51').hidden=true;")
r("function reset(){clearDiaryComments133();","function reset(){diaryOpenIntent136=null;clearCoachDaily136();clearDiaryComments133();")
r(" const status=$('contactQuickChatCountV1');if(status)"," const daily=$('coachDaily136').querySelector('[data-coach-unread136]');if(daily)daily.textContent=Number.isInteger(count)&&count>=0?(count?'未読 '+(count>=1000?'1,000件以上':count+'件'):'未読なし'):'未読数を確認できません';\n const status=$('contactQuickChatCountV1');if(status)")
r('async function openStaffDashboard040(){','''let coachDailyGeneration136=0,diaryOpenIntent136=null;
function clearCoachDaily136(){coachDailyGeneration136++;const panel=$('coachDaily136');panel.hidden=true;panel.replaceChildren();}
function coachOwnTeam136(t){return teamNotesMembership052.some(m=>m.role==='coach'&&m.teams?.id===t)&&[...$('team21').options].some(o=>o.value===t);}
function switchCoachTeam136(t){
 if(!coachOwnTeam136(t))return false;
 if($('team21').value!==t){$('team21').value=t;$('team21').dispatchEvent(new Event('change'));}
 return true;
}
function openCoachDiary136(t,a,log){
 if(!switchCoachTeam136(t))return;
 diaryOpenIntent136={session:token,team:t,athlete:a,log};
 chooseCloudTab49('records');const panel=$('diary39'),root=$('diaryHistory132');
 if(root.querySelector('[data-coach-correction-v1],[data-coach-comment-v1]')){
  diaryOpenIntent136=null;panel.open=true;$('diaryStatus39').textContent='編集中の記録を保存または取消してから、対象選手を選択してください。';
 }else if(panel.open){void loadDiary39();}else panel.open=true;
 panel.querySelector('summary').focus({preventScroll:true});panel.scrollIntoView({block:'start'});
}
function renderCoachDaily136(team,baseCurrent){
 clearCoachDaily136();if(!token||!coachOwnTeam136(team))return;
 const generation=coachDailyGeneration136,session=token,panel=$('coachDaily136'),day=trainingToday039();
 panel.hidden=false;
 const current=()=>baseCurrent()&&session===token&&generation===coachDailyGeneration136&&!panel.hidden&&coachOwnTeam136(team);
 const title=scheduleElement037('h2','今日の確認');title.id='coachDailyTitle136';
 const label=scheduleElement037('p',teamNotesMembership052.find(m=>m.role==='coach'&&m.teams?.id===team)?.teams?.name||'選択中のチーム');
 const refresh=scheduleButton037('今日の確認を更新',()=>{if(current())renderCoachDaily136(team,baseCurrent);});
 const attendance=scheduleElement037('div');attendance.className='homeCard52';
 const links=scheduleElement037('div');links.className='coach-daily-links136';
 const makeup=scheduleButton037('振替申請の確認へ',()=>{
  if(!current()||!switchCoachTeam136(team))return;chooseCloudTab49('schedule');
  const pane=$('makeupCoach50');pane.open=true;pane.querySelector('summary').focus({preventScroll:true});pane.scrollIntoView({block:'start'});
 });
 const makeupCount=scheduleElement037('small','確認中…');makeup.append(makeupCount);
 const chat=scheduleButton037('チームの未読連絡へ',()=>{if(current())openChatContactV1(true);});
 const chatCount=scheduleElement037('small');chatCount.dataset.coachUnread136='';const unread=chatUnreadOwnerV1?.session===session&&chatUnreadOwnerV1?.owner===uid?chatUnreadBaselineV1:null;
 chatCount.textContent=Number.isInteger(unread)&&unread>=0?(unread?'未読 '+(unread>=1000?'1,000件以上':unread+'件'):'未読なし'):'未読数を確認中…';
 chat.append(chatCount,scheduleElement037('small','全所属チーム'));
 links.append(makeup,chat);
 const diaryTitle=scheduleElement037('h3','最近の練習日誌'),diaryStatus=scheduleElement037('p','日誌を取得中…'),diaryList=scheduleElement037('div');
 diaryStatus.setAttribute('role','status');diaryList.className='coach-recent-diary136';
 panel.append(title,label,refresh,attendance,links,diaryTitle,diaryStatus,diaryList);
 void renderCoachAttendance136(attendance,team,day,current,true);
 void request('/rest/v1/makeup_requests?'+new URLSearchParams({team_id:'eq.'+team,status:'eq.pending',select:'id,team_id,status',limit:'101',order:'id.asc'})).then(rows=>{
  if(!current())return;
  if(!Array.isArray(rows)||rows.length>101||new Set(rows.map(r=>r.id)).size!==rows.length||rows.some(r=>!r.id||r.team_id!==team||r.status!=='pending'))throw Error('振替の範囲');
  makeupCount.textContent=rows.length>100?'確認待ち100件以上':rows.length?'確認待ち '+rows.length+'件':'確認待ちなし';
 }).catch(()=>{if(current())makeupCount.textContent='確認待ち件数を取得できません';});
 const diaryQuery={team_id:'eq.'+team,select:'id,team_id,athlete_id,log_date,detail,session_kind,athletes!training_logs_team_id_athlete_id_fkey!inner(id,name,status)', 'athletes.status':'eq.active',log_date:'lte.'+day,order:'log_date.desc,id.desc',limit:'11'};
 void request('/rest/v1/training_logs?'+new URLSearchParams(diaryQuery)).then(rows=>{
  if(!current())return;
  if(!Array.isArray(rows)||rows.length>11||new Set(rows.map(r=>r.id)).size!==rows.length||rows.some(r=>!r.id||r.team_id!==team||r.athletes?.id!==r.athlete_id||r.athletes?.status!=='active'||typeof r.athletes.name!=='string'||!/^\\d{4}-\\d{2}-\\d{2}$/.test(r.log_date)||(r.detail!=null&&typeof r.detail!=='string')))throw Error('日誌の範囲');
  diaryStatus.textContent=rows.length?'練習日が新しい順に'+Math.min(rows.length,10)+'件を表示。確認済み・未確認の区別ではありません。':'最近の練習日誌はありません。';
  for(const row of rows.slice(0,10)){
   const info=calendarDiaryContentV1(row.detail??'');
   const button=scheduleButton037(row.athletes.name+' ／ '+familyDateLabelV1(row.log_date)+' '+(sessionKinds039[row.session_kind]||''),()=>{if(current())openCoachDiary136(team,row.athlete_id,row.id);});
   const hint=scheduleElement037('span',[info.kind,info.menu].filter(Boolean).join(' ／ '));hint.className='recent-diary-menu136';button.append(hint);diaryList.append(button);
  }
  if(rows.length>10)diaryList.append(scheduleElement037('p','以前の日誌は記録タブから確認できます。'));
 }).catch(()=>{if(current())diaryStatus.textContent='日誌を取得できませんでした。今日の確認を更新してください。';});
}
async function openStaffDashboard040(){''')
r(" if(!staffPanelAllowed040){view.replaceChildren();void loadDashboard51(managedTeam,current);return;}"," if(!staffPanelAllowed040){view.replaceChildren();renderCoachDaily136(managedTeam,current);void loadDashboard51(managedTeam,current);return;}")
r("  if(!teams.length){view.replaceChildren();if(managedTeam)void loadDashboard51(managedTeam,current);appendStaffThreads040(view,current);return;}","  if(!teams.length){view.replaceChildren();renderCoachDaily136(managedTeam,current);if(managedTeam)void loadDashboard51(managedTeam,current);appendStaffThreads040(view,current);return;}")
r("   void loadDashboard51(t,alive);","   renderCoachDaily136(t,alive);void loadDashboard51(t,alive);")
r("view.textContent='スタッフの所属を確認できませんでした。';if(managedTeam)void loadDashboard51(managedTeam,current);","view.textContent='スタッフの所属を確認できませんでした。';renderCoachDaily136(managedTeam,current);if(managedTeam)void loadDashboard51(managedTeam,current);")
r("else{$('dashboard51').hidden=true;$('dashboardCounts51').textContent='';$('staffDashboardBody040').replaceChildren();}};","else{clearCoachDaily136();$('dashboard51').hidden=true;$('dashboardCounts51').textContent='';$('staffDashboardBody040').replaceChildren();}};")
# One-time exact jump when roster load completes; if existing draft is open do not replace it.
r("  picker.disabled=!rows.length;status.textContent=rows.length?'選手を選ぶと、記入済みの日誌が表示されます。':'在籍選手がいません。';","""  picker.disabled=!rows.length;status.textContent=rows.length?'選手を選ぶと、記入済みの日誌が表示されます。':'在籍選手がいません。';
  const intent=diaryOpenIntent136;if(intent?.session===session&&intent.team===team){
   if(rows.some(a=>a.id===intent.athlete)){picker.value=intent.athlete;picker.onchange?.();}
   else{diaryOpenIntent136=null;status.textContent='この選手の日誌を開けませんでした。選手一覧を確認してください。';}
  }""")
r("   if(append){list.inert=false;list.children[firstNew]?.focus();}\n  }catch(e){if(valid()){if(e?.isAccessError)denied();","""   if(append){list.inert=false;list.children[firstNew]?.focus();}
   if(recordMode&&!append){
    const intent=diaryOpenIntent136;
    if(intent?.session===session&&intent.team===team&&intent.athlete===athlete.id){
     diaryOpenIntent136=null;const item=[...list.children].find(el=>el.dataset.coachDiaryId===intent.log);
     if(item){item.open=true;item.querySelector('summary')?.focus({preventScroll:true});item.scrollIntoView({block:'start'});}
    }
   }
  }catch(e){if(valid()){if(e?.isAccessError)denied();""")
r(" else if($('diary39').open)$('diary39').open=false;"," else{diaryOpenIntent136=null;if($('diary39').open)$('diary39').open=false;}")
r('#cloud20 .attendance-badge135[data-status135=unknown]{background:#fff0ce;color:#765000}', '''#cloud20 .attendance-badge135[data-status135=unknown]{background:#fff0ce;color:#765000}
#cloud20 #coachDaily136{padding:10px;border:1px solid #e6d0dc;background:#fff8fb;border-radius:12px;margin:8px 0;min-width:0}
#cloud20 #coachDaily136 h2{font-size:1.1rem;color:#84224b;margin:4px 0}
#cloud20 #coachDaily136 h3{margin:12px 0 6px;font-size:1rem}
#cloud20 .coach-daily-links136{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px;margin:12px 0}
#cloud20 .coach-daily-links136 button{min-height:64px;width:100%;padding:8px 4px;margin:0;overflow-wrap:anywhere;font-size:.86rem}
#cloud20 .coach-daily-links136 small{display:block;font-size:.78rem;margin-top:3px}
#cloud20 .coach-recent-diary136 button{display:block;text-align:left;width:100%;min-height:50px;margin:5px 0;padding:8px 7px;border:1px solid #e4d0dd;background:#fff;color:#562437;border-radius:8px;font-weight:650;font-size:.85rem;overflow-wrap:anywhere}
#cloud20 .recent-diary-menu136{display:block;color:#574a54;font-weight:500;margin-top:3px;overflow-wrap:anywhere}
''')
r('function clearDiary39(){\n diaryGeneration39++;','function clearDiary39(){\n diaryOpenIntent136=null;diaryGeneration39++;')
r('β版 0.52（更新135）','β版 0.52（更新136）')
i.write_text(s);sw=w.read_text();assert sw.count('ui135')==1;w.write_text(sw.replace('ui135','ui136'));print(sha(i),sha(w))
