"""β187 -> β188: show verified competition participants in event detail without expanding RLS."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1]);s=p.read_text()
assert hashlib.sha256(p.read_bytes()).hexdigest()=='9acc23357acb06add1846814a5cb03074bf63a12b8d86499598ca70a6ef210d4'
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:140],s.count(a))
 s=s.replace(a,b)
rep('（更新187）','（更新188）')
rep("  tools120?.badges();\n  function appendEventCard(r,target){", """  tools120?.badges();
  // Same authenticated scope as the existing attendance detail. Never expose
  // the total or names of other children in a member view (RLS is unchanged).
  function competitionRoster188(r,card){
   const panel=scheduleElement037('section');panel.dataset.meetRoster188=r.id;
   panel.style.cssText='background:#fff3f8;border:1px solid #e9ccda;border-radius:10px;padding:10px;margin:8px 0;overflow-wrap:anywhere';
   const heading=scheduleElement037('h4','出場選手'),status=scheduleElement037('p'),list=scheduleElement037('ul');
   heading.style.margin='0 0 6px';status.setAttribute('role','status');status.style.margin='4px 0';list.style.cssText='list-style:none;padding:0;margin:0';
   panel.append(heading,status,list);
   if(!r.common){
    status.textContent='個人の大会予定';
    const name=people.get(r.athlete_id);if(name)list.append(scheduleElement037('li',name));
    return panel;
   }
   if(!r.attendance_required){status.textContent='この大会に出欠対象は設定されていません。';return panel;}
   const personId=person.select.value;
   if(!coach&&!people.has(personId)){status.textContent='表示する選手を選択してください。';return panel;}
   const isCurrent=()=>current()&&card.isConnected&&(coach||person.select.value===personId);
   const query={team_id:'eq.'+team,event_id:'eq.'+r.id,select:'team_id,event_id,athlete_id,status',order:'athlete_id',...(coach?{}:{athlete_id:'eq.'+personId})};
   let generation=0;
   async function load(){
    const rev=++generation,valid=()=>isCurrent()&&rev===generation;
    if(!valid())return;list.replaceChildren();status.textContent='出場選手を確認中…';
    try{
     const found=await scheduleRows037('event_attendance',query,valid);
     if(!valid())return;
     if(!Array.isArray(found)||found.some(row=>!row||row.team_id!==team||row.event_id!==r.id||typeof row.athlete_id!=='string'||!row.athlete_id||(!coach&&row.athlete_id!==personId))||new Set(found.map(x=>x.athlete_id)).size!==found.length)throw Error('出場選手の範囲が一致しません');
     if(!found.length){status.textContent=coach?'出場選手はまだ登録されていません。':(parentView?'表示中のお子さんは出場対象に登録されていません。':'本人は出場対象に登録されていません。');return;}
     const attending=found.filter(row=>row.status==='attending').length;
     status.textContent=coach?'出場予定 '+attending+'人 ／ 登録 '+found.length+'人':parentView?'表示中のお子さんの出場予定':'本人の出場予定';
     const order={attending:0,undecided:1,absent:2};
     for(const row of found.sort((a,b)=>(order[a.status]??3)-(order[b.status]??3)||(people.get(a.athlete_id)||'').localeCompare(people.get(b.athlete_id)||'','ja'))){
      const line=scheduleElement037('li'),name=scheduleElement037('strong',people.get(row.athlete_id)||'氏名未取得の登録選手'),badge=scheduleElement037('small',attendanceStatusV1[row.status]||'確認が必要');
      line.style.cssText='display:flex;justify-content:space-between;gap:8px;align-items:center;flex-wrap:wrap;padding:5px 0;border-bottom:1px solid #ecdce2';
      badge.style.cssText='font-weight:bold;color:'+(row.status==='attending'?'#226c58':row.status==='absent'?'#b4434c':'#81511e');
      line.append(name,badge);list.append(line);
     }
    }catch{if(valid()){list.replaceChildren();status.replaceChildren('出場選手を確認できませんでした。',scheduleButton037('出場選手を再取得',load));}}
   }
   // The parent section can be attached just after the event card. Wait until
   // this draw is complete and verify it is still attached before issuing reads.
   queueMicrotask(load);
   return panel;
  }
  function appendEventCard(r,target){""")
rep("""   for(const [label,value] of [['備考',parts.notes],['出場種目',r.discipline],['目標記録',r.goal]])if(value)card.append(scheduleElement037('p',label+'：'+value));
   if(!r.menu""","""   for(const [label,value] of [['備考',parts.notes],['出場種目',r.discipline],['目標記録',r.goal]])if(value)card.append(scheduleElement037('p',label+'：'+value));
   if(r.kind==='competition')card.append(competitionRoster188(r,card));
   if(!r.menu""")
p.write_text(s)
