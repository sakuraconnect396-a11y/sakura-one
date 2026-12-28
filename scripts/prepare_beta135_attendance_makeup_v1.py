"""Beta134 -> beta135: scoped confirmed attendance filters and makeup status summaries."""
import hashlib,sys
from pathlib import Path
d=Path(sys.argv[1])/'dist';i=d/'index.html';w=d/'sw.js'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(i)=='7556d38a62334f6ecd8176dcfa52e87cd570654d8e49f133e9c468d8addf34ec'
assert sha(w)=='35a188018a273c7e1a168c17a3605833e57a581a51fd0608974827c7a6b81014'
s=i.read_text()
def r(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
# Accessible status chips; both summary and filters are based on already-read records.
r('function appendAttendance44(panel,team,athlete,session,openMakeup,writeDiary){','''function attendanceChips135(label){
 const group=scheduleElement037('div');group.className='attendance-chips135';group.setAttribute('role','group');group.setAttribute('aria-label',label);
 return {group,paint(selected,items,choose){
  const focused=group.contains(document.activeElement)?document.activeElement.dataset.choice135:null;
  group.replaceChildren();
  for(const [value,title,count] of items){
   const b=scheduleButton037(title+' '+count,()=>choose(value));b.dataset.choice135=value;b.setAttribute('aria-pressed',String(selected===value));b.className=selected===value?'primary':'soft';group.append(b);
  }
  if(focused)Array.from(group.children).find(b=>b.dataset.choice135===focused)?.focus({preventScroll:true});
 }};
}
function attendanceBadge135(status){
 const badge=scheduleElement037('strong',({attending:'参加予定',absent:'欠席',undecided:'未定',unknown:'確認が必要'})[status]||'確認が必要');
 badge.className='attendance-badge135';badge.dataset.status135=status;return badge;
}
function appendAttendance44(panel,team,athlete,session,openMakeup,writeDiary){''')
r(' let generation=0, venueFilter=\'\', period=\'month\', anchor=trainingToday039(), selectedDay=\'\';',' let generation=0, venueFilter=\'\', period=\'month\', anchor=trainingToday039(), selectedDay=\'\', answerFilter135=\'all\';')
r('   const noEvents=document.createElement(\'p\');noEvents.setAttribute(\'role\',\'status\');root.append(noEvents);','''   const answers=attendanceChips135('出欠状況で絞り込む');
   const answerStatus=scheduleElement037('p');answerStatus.setAttribute('role','status');
   root.append(scheduleElement037('h4','出欠の回答状況'),answers.group,answerStatus);
   const noEvents=document.createElement('p');noEvents.setAttribute('role','status');root.append(noEvents);''')
r('''    let remaining=0;
    for(const [form,id,event] of forms){
     form.hidden=!matchesVenue(id)||(!!range&&!familyEventOverlapsV1(event,selectedDay||range[0],selectedDay?dayEnd:range[1]));
     if(!form.hidden)remaining++;
    }
    noEvents.hidden=remaining>0;
    noEvents.textContent=selectedDay?'この日に出欠対象の予定はありません。':range?'選んだ期間・拠点に出欠対象の予定はありません。':venueFilter?'この拠点の出欠対象予定はありません。':'今後の出欠対象予定はありません。';''','''    const inRange=forms.filter(([,id,event])=>matchesVenue(id)&&(!range||familyEventOverlapsV1(event,selectedDay||range[0],selectedDay?dayEnd:range[1])));
    const count=value=>inRange.filter(([form])=>form.dataset.savedStatus135===value).length;
    const options=[['all','すべて',inRange.length+'件'],['attending','参加予定',count('attending')+'件'],['absent','欠席',count('absent')+'件'],['undecided','未定',count('undecided')+'件'],['unknown','確認が必要',count('unknown')+'件']];
    answers.paint(answerFilter135,options,v=>{answerFilter135=v;filter();});
    let remaining=0;
    for(const f of forms){const form=f[0];form.hidden=!inRange.includes(f)||(answerFilter135!=='all'&&answerFilter135!==form.dataset.savedStatus135);if(!form.hidden)remaining++;}
    answerStatus.textContent='表示 '+remaining+'件 ／ 対象 '+inRange.length+'件。未定は欠席とは別です。保存された回答を表示しています。';
    noEvents.hidden=remaining>0;
    noEvents.textContent=inRange.length?'選んだ回答状況の予定はありません。':selectedDay?'この日に出欠対象の予定はありません。':range?'選んだ期間・拠点に出欠対象の予定はありません。':venueFilter?'この拠点の出欠対象予定はありません。':'今後の出欠対象予定はありません。';''')
r("title.textContent=[dateRange,event.title,names.get(event.calendar_location_id),event.location].filter(Boolean).join(' ／ ');","title.textContent=[dateRange,event.title,names.get(event.calendar_location_id),event.location].filter(Boolean).join(' ／ ');\n    const badge=attendanceBadge135(['attending','absent','undecided'].includes(row.status)?row.status:'unknown');form.dataset.savedStatus135=['attending','absent','undecided'].includes(row.status)?row.status:'unknown';")
r("    form.append(title);const practice=eventParts47(event.event_type,event.notes).menu;","    form.append(title,badge);const practice=eventParts47(event.event_type,event.notes).menu;")
r("       savedAt=saved.updated_at;savedStatus=saved.status;restore?.remove();msg.textContent='保存しました。';","       savedAt=saved.updated_at;savedStatus=saved.status;form.dataset.savedStatus135=savedStatus;badge.replaceWith(Object.assign(attendanceBadge135(savedStatus),{id:badge.id}));restore?.remove();msg.textContent='保存しました。';")
# Use a persistent badge node for later successful writes.
s=s.replace("badge.replaceWith(Object.assign(attendanceBadge135(savedStatus),{id:badge.id}));","badge.textContent=attendanceBadge135(savedStatus).textContent;badge.dataset.status135=savedStatus;")
r("       stale=true;restore?.remove();reload.hidden=false;","       stale=true;form.dataset.savedStatus135='unknown';badge.textContent='確認が必要';badge.dataset.status135='unknown';restore?.remove();reload.hidden=false;")
r("savedStatus='';msg.textContent='保存結果を確認できませんでした。通信状態を確認し、もう一度お試しください。';","stale=true;savedStatus='';form.dataset.savedStatus135='unknown';badge.textContent='確認が必要';badge.dataset.status135='unknown';msg.textContent='保存結果を確認できませんでした。最新の回答を読み直してください。';reload.hidden=false;")
r("save.disabled=stale;savingRow=false;syncMakeup();}","save.disabled=stale;savingRow=false;syncMakeup();filter();}")
# Guardian/athlete makeup summary filter. No network/mutation on filters.
r(" let generation=0, requestedSource='',requestedTarget='';"," let generation=0, requestedSource='',requestedTarget='',historyFilter135='all';")
r(" let shown=0;\n const more=document.createElement('button');more.type='button';more.textContent='さらに50件を表示';\n const appendHistory=()=>{const end=Math.min(shown+50,history.length);for(;shown<end;shown++)historyArea.insertBefore(makeupHistoryCard82(history[shown],eventsById,label),more);more.hidden=shown>=history.length;};\n historyArea.append(more);more.onclick=appendHistory;appendHistory();",""" let shown=0,filteredHistory=history;
 const historyChips=attendanceChips135('振替の状況で絞り込む'),historyList=scheduleElement037('div'),historyCount=scheduleElement037('p');historyCount.setAttribute('role','status');
 const more=document.createElement('button');more.type='button';more.textContent='さらに50件を表示';
 const appendHistory=()=>{const end=Math.min(shown+50,filteredHistory.length);for(;shown<end;shown++)historyList.append(makeupHistoryCard82(filteredHistory[shown],eventsById,label));more.hidden=shown>=filteredHistory.length;};
 function filterHistory(value){historyFilter135=value;filteredHistory=value==='all'?history:history.filter(h=>h.status===value);shown=0;historyList.replaceChildren();
  historyChips.paint(value,[['all','すべて',history.length+'件'],...['pending','approved','rejected'].map(k=>[k,({pending:'確認待ち',approved:'承認済み',rejected:'見送り'})[k],history.filter(h=>h.status===k).length+'件'])],filterHistory);
  historyCount.textContent=filteredHistory.length?'対象 '+filteredHistory.length+'件':'この状況の申請はありません。';appendHistory();
 }
 historyArea.append(historyChips.group,historyCount,historyList,more);more.onclick=appendHistory;filterHistory(historyFilter135);""")
# Coach roster: only existing active rows counted, full history remains available.
r("     const active=rows.filter(x=>x.athletes?.status==='active');","     if(rows.some(row=>!row.athlete_id)||new Set(rows.map(row=>row.athlete_id)).size!==rows.length)throw Error('出欠一覧が重複しています。');\n     const active=rows.filter(x=>x.athletes?.status==='active');")
r("     for(const row of rows){\n      const entry=document.createElement('div'),line=document.createElement('p');","""     const rosterChips=attendanceChips135('選手の出欠状況で絞り込む'),rosterList=scheduleElement037('div'),rosterCount=scheduleElement037('p');rosterCount.setAttribute('role','status');
     const rosterEntries=[];body.append(rosterChips.group,rosterCount,rosterList);
     let rosterChoice='all';
     function applyRoster(value){
      rosterChoice=value;
      const eligible=(row,k)=>k==='all'||k==='former'&&row.athletes?.status!=='active'||row.athletes?.status==='active'&&(row.status===k||k==='unknown'&&!['attending','absent','undecided'].includes(row.status));
      const opts=[['all','すべて',rows.length+'名'],['attending','参加予定',active.filter(r=>r.status==='attending').length+'名'],['absent','欠席',active.filter(r=>r.status==='absent').length+'名'],['undecided','未定',active.filter(r=>r.status==='undecided').length+'名']];
      const unknown=active.filter(r=>!['attending','absent','undecided'].includes(r.status)).length;if(unknown)opts.push(['unknown','確認が必要',unknown+'名']);
      if(rows.length!==active.length)opts.push(['former','現在は在籍外',rows.length-active.length+'名']);
      rosterChips.paint(value,opts,applyRoster);
      let count=0;for(const [row,entry] of rosterEntries){entry.hidden=!eligible(row,value);if(!entry.hidden)count++;}
      rosterCount.textContent='表示 '+count+'名。未定と欠席は別です。現在在籍の登録済み選手だけを集計しています。';
     }
     for(const row of rows){
      const entry=document.createElement('div'),line=document.createElement('p');entry.className='attendance-roster-row135';""")
r("      entry.append(line);body.append(entry);\n      appendAttendanceHistoryV1(entry,team,event.id,row.athlete_id,visible);\n     }","      entry.append(line);rosterList.append(entry);rosterEntries.push([row,entry]);\n      appendAttendanceHistoryV1(entry,team,event.id,row.athlete_id,visible);\n     }\n     applyRoster(rosterChoice);")
# Direct coach link to existing makeup section (no writes).
r('<section id="events46"><h2>大会・練習の出欠管理</h2><p>出欠の確認は、対象月と予定を選びます。</p>','<section id="events46"><h2>大会・練習の出欠管理</h2><p>出欠の確認は、対象月と予定を選びます。</p><button type="button" class="soft" id="makeupJump135" style="min-height:44px;width:100%">振替申請の確認へ</button>')
r("$('makeupRefresh50').onclick=loadMakeup50;","$('makeupJump135').onclick=()=>{if(!token||!$('team21').value||$('events46').hidden)return;const panel=$('makeupCoach50');panel.open=true;panel.querySelector('summary').focus({preventScroll:true});panel.scrollIntoView({block:'start'});};\n$('makeupRefresh50').onclick=loadMakeup50;")
# Search existing coach pending list without modifying pending operations.
r("  const display=[...offList.map(a=>a.row),...pending];let shown=0;","""  const display=[...offList.map(a=>a.row),...pending];let shown=0,filteredDisplay=display;
  const search=scheduleElement037('input');search.type='search';search.placeholder='選手名・日付・拠点';search.setAttribute('aria-label','振替申請を検索');
  const searchCount=scheduleElement037('p');searchCount.setAttribute('role','status');root.insertBefore(search,list);root.insertBefore(searchCount,list);
  const normalize=text=>String(text??'').normalize('NFKC').toLowerCase().replace(/\\s/g,'');""")
r("  function append(){if(!current())return;const end=Math.min(shown+50,display.length);for(;shown<end;shown++)list.append(render(display[shown]));more.hidden=shown===display.length;}\n  more.onclick=append;append();","""  function append(){if(!current())return;const end=Math.min(shown+50,filteredDisplay.length);for(;shown<end;shown++)list.append(render(filteredDisplay[shown]));more.hidden=shown===filteredDisplay.length;}
  function filterSearch(){const q=normalize(search.value);filteredDisplay=display.filter(r=>{
   const source=byId.get(r.source_event_id),target=byId.get(r.target_event_id);
   return normalize([names.get(r.athlete_id),source?makeupCoachEventLabel83(source,sites):'',target?makeupCoachEventLabel83(target,sites):''].join(' ')).includes(q);
  });shown=0;list.replaceChildren();searchCount.textContent='表示対象 '+filteredDisplay.length+'件 ／ 全'+display.length+'件';append();}
  search.oninput=filterSearch;more.onclick=append;filterSearch();""")
r('#cloud20 .diary-sheet-date134 small{display:block;font-size:.68rem;font-weight:600}', '''#cloud20 .diary-sheet-date134 small{display:block;font-size:.68rem;font-weight:600}
#cloud20 .attendance-chips135{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px;margin:8px 0;min-width:0}
#cloud20 .attendance-chips135 button{min-height:44px;width:100%;margin:0;padding:7px 4px;white-space:normal;overflow-wrap:anywhere;font-size:.85rem}
#cloud20 .attendance-roster-row135{padding:7px 9px;border-bottom:1px solid #eadce3;overflow-wrap:anywhere}
#cloud20 .attendance-roster-row135 p{margin:4px 0}
#cloud20 .attendance-badge135{display:inline-block;padding:5px 10px;border-radius:6px;background:#f0e7ec;color:#654358;margin:3px 0;font-size:.85rem}
#cloud20 .attendance-badge135[data-status135=attending]{background:#e2f2e9;color:#185c3b}
#cloud20 .attendance-badge135[data-status135=absent]{background:#fce8e9;color:#a22535}
#cloud20 .attendance-badge135[data-status135=unknown]{background:#fff0ce;color:#765000}
''')
r('β版 0.52（更新134）','β版 0.52（更新135）')
i.write_text(s);sw=w.read_text();assert sw.count('ui134')==1;w.write_text(sw.replace('ui134','ui135'));print(sha(i),sha(w))
