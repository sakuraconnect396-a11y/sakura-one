"""β189 -> 190: open the exact existing event's participant-add UI from calendar details."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1]);s=p.read_text()
assert hashlib.sha256(p.read_bytes()).hexdigest()=='b2fa0e4b24223c3604f1bd471bcf7e012f3f2e1cba1327bc703195d2d76432e0'
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:150],s.count(a))
 s=s.replace(a,b)
rep('（更新189）','（更新190）')
rep("let eventsGeneration46=0;", '''let eventsGeneration46=0;
function refreshCalendarRoster190(team,event){
 for(const panel of $('seasonScheduleBody037').querySelectorAll('[data-meet-roster188]')){
  if(panel.dataset.rosterTeam190===team&&panel.dataset.meetRoster188===event)panel.rosterRefresh190?.();
 }
}''')
rep("   queueMicrotask(load);\n   return panel;", "   if(coach){panel.dataset.rosterTeam190=team;panel.rosterRefresh190=load;}\n   queueMicrotask(load);\n   return panel;")
rep("     if(rows.some(row=>!row.athlete_id)||new Set(rows.map(row=>row.athlete_id)).size!==rows.length)throw Error('出欠一覧が重複しています。');", "     if(rows.some(row=>!row.athlete_id)||new Set(rows.map(row=>row.athlete_id)).size!==rows.length)throw Error('出欠一覧が重複しています。');\n     if(checked)refreshCalendarRoster190(team,event.id);")

rep("""   let generation=0;
   async function load(){
    const rev=++generation,valid=()=>isCurrent()&&rev===generation;""","""   let generation=0;
   // Reuse the existing coach-only attendance editor and its checked roster
   // registration. No new write endpoint and no duplicate editor.
   const rosterShortcut190=scheduleButton037('出場選手を追加',async()=>{
    if(!coach||!isCurrent()||rosterShortcut190.disabled||$('team21').value!==team)return;
    const today=trainingToday039();
    if(r.cancelled||r.end_date<today)return;
    rosterShortcut190.disabled=true;shortcutStatus190.textContent='選手の追加画面を開いています…';
    try{
     eventsHistoryMonthV1=(r.start_date<today?today:r.start_date).slice(0,7);
     await loadEvents46(true);
     if(!isCurrent()||$('team21').value!==team)return;
     const matches=[...$('eventsList46').querySelectorAll('details[data-competition-event190]')].filter(el=>
      el.dataset.competitionEvent190===r.id&&el.dataset.competitionDate190===r.start_date&&el.dataset.competitionTitle190===r.title&&el.dataset.competitionAvailable190==='true');
     if(matches.length!==1)throw Error('大会を確認できません');
     const target=matches[0];target.dataset.focusRoster190='true';target.open=true;
     target.querySelector('summary').focus({preventScroll:true});target.scrollIntoView({block:'start'});
     shortcutStatus190.textContent='';
    }catch{if(isCurrent())shortcutStatus190.textContent='選手の追加画面を開けませんでした。大会の予定を読み直してお試しください。';}
    finally{if(isCurrent())rosterShortcut190.disabled=false;}
   });
   const shortcutStatus190=scheduleElement037('p');shortcutStatus190.setAttribute('role','status');shortcutStatus190.style.margin='4px 0';
   function showShortcut190(){
    if(coach&&!r.cancelled&&r.end_date>=trainingToday039()&&!rosterShortcut190.isConnected){
     panel.append(rosterShortcut190,shortcutStatus190);rosterShortcut190.style.minHeight='44px';
    }
   }
   async function load(){
    const rev=++generation,valid=()=>isCurrent()&&rev===generation;""")
rep("""     if(!found.length){status.textContent=coach?'出場選手はまだ登録されていません。':(parentView?'表示中のお子さんは出場対象に登録されていません。':'本人は出場対象に登録されていません。');return;}""","""     showShortcut190();
     if(!found.length){status.textContent=coach?'出場選手はまだ登録されていません。':(parentView?'表示中のお子さんは出場対象に登録されていません。':'本人は出場対象に登録されていません。');return;}""")
rep("""    }catch{if(valid()){list.replaceChildren();status.replaceChildren('出場選手を確認できませんでした。',scheduleButton037('出場選手を再取得',load));}}""","""    }catch{if(valid()){rosterShortcut190.remove();shortcutStatus190.remove();list.replaceChildren();status.replaceChildren('出場選手を確認できませんでした。',scheduleButton037('出場選手を再取得',load));}}""")
rep("""head.textContent=[event.cancelled?'【中止】':'',period,event.start_time?.slice(0,5),event.title,[...locationControl.options].find(o=>o.value&&o.value===event.calendar_location_id)?.textContent,event.location].filter(Boolean).join(' ／ ');const past=(event.end_date||event.event_date)<today;card.append(head,body);list.append(card);""","""head.textContent=[event.cancelled?'【中止】':'',period,event.start_time?.slice(0,5),event.title,[...locationControl.options].find(o=>o.value&&o.value===event.calendar_location_id)?.textContent,event.location].filter(Boolean).join(' ／ ');const past=(event.end_date||event.event_date)<today;
   if(event.event_type==='competition'){
    card.dataset.competitionEvent190=event.id;card.dataset.competitionDate190=event.event_date;card.dataset.competitionTitle190=event.title;card.dataset.competitionAvailable190=String(!past&&event.cancelled===false);
   }
   card.append(head,body);list.append(card);
   function focusRoster190(node){
    if(card.dataset.focusRoster190!=='true'||!current()||!card.open||!node.isConnected)return;
    delete card.dataset.focusRoster190;node.tabIndex=-1;node.focus({preventScroll:true});node.scrollIntoView({block:'start'});
   }""")
rep("""        candidatePane.textContent=athletes.length?'追加できる在籍選手はいません。':'在籍選手がいません。上の「選手登録を開く」から追加できます。';
        return;""","""        candidatePane.textContent=athletes.length?'追加できる在籍選手はいません。':'在籍選手がいません。上の「選手登録を開く」から追加できます。';
        focusRoster190(candidatePane);return;""")
rep("""       msg.setAttribute('role','status');form.append(save,msg);candidatePane.replaceChildren(form);
       if(checked&&registration?.ids===checked)registration=null;""","""       msg.setAttribute('role','status');form.append(save,msg);candidatePane.replaceChildren(form);focusRoster190(candidatePane);
       if(checked&&registration?.ids===checked)registration=null;""")
rep("""       candidatePane.replaceChildren('追加候補を取得できませんでした。表示中の出欠と履歴は確認できます。',retry);""","""       candidatePane.replaceChildren('追加候補を取得できませんでした。表示中の出欠と履歴は確認できます。',retry);focusRoster190(candidatePane);""")
rep("""     body.replaceChildren(registration&&!registration.sending?'登録状況をまだ確認できません。再送せず、出欠詳細を再取得してください。':'出欠詳細をすべて取得できませんでした。',retry);""","""     body.replaceChildren(registration&&!registration.sending?'登録状況をまだ確認できません。再送せず、出欠詳細を再取得してください。':'出欠詳細をすべて取得できませんでした。',retry);focusRoster190(body);""")
rep("   card.ontoggle=()=>{if(card.open)refresh();else revision++;};","   card.ontoggle=()=>{if(card.open)refresh();else {revision++;delete card.dataset.focusRoster190;}};")
p.write_text(s)
