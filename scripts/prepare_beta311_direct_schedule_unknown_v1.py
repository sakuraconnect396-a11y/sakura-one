"""Recover ambiguous single calendar writes without blind resend, using existing reads."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='592e7c1252c9f30a31b3aa1d2ac35af57edeb4e2faea2c949c29c77cc1e8f9ad'
s=p.read_text()
def swap(a,b):
 global s
 assert s.count(a)==1,a[:130]
 s=s.replace(a,b)
swap('function reset(){plannerPending310.clear();','function reset(){directSchedulePending311.clear();directSchedulePaint311=null;plannerPending310.clear();')
swap('function renderSchedule037(view,{team,coach,athletes,locations,affiliations,current}){','''const directSchedulePending311=new Map();
let directSchedulePaint311=null;
function directScheduleRejected311(e){return e?.isAccessError||['23505','23503','40001','42501','23514','22P02'].includes(e?.code);}
function renderSchedule037(view,{team,coach,athletes,locations,affiliations,current}){''')
swap("const rosterRecover186=scheduleElement037('section');rosterRecover186.hidden=true;","""const rosterRecover186=scheduleElement037('section');rosterRecover186.hidden=true;
 const directPanel311=scheduleElement037('section');directPanel311.dataset.directSchedulePending311='';
 directPanel311.hidden=true;directPanel311.style.cssText='border:1px solid #d7ab55;background:#fff7e0;border-radius:12px;padding:12px;margin:10px 0;overflow-wrap:anywhere';
 const directKey311=JSON.stringify([team,coach?'coach':'athlete']);
 const directPending311=()=>directSchedulePending311.get(directKey311);
 const directAllowed311=tx=>current()&&!!tx&&(tx.common?coach:!coach&&editable.some(a=>a.id===tx.athlete));
 function directGuard311(){
  if(!directPending311())return false;
  drawDirectPending311();if(!directPanel311.hidden)directPanel311.scrollIntoView({block:'center'});return true;
 }
 function drawDirectPending311(){
  if(!current())return;
  const tx=directPending311();
  directPanel311.replaceChildren();directPanel311.hidden=!directAllowed311(tx);
  if(directPanel311.hidden)return;
  const el=scheduleElement037,btn=scheduleButton037;
  directPanel311.append(el('h3',tx.phase==='sending'?'予定を保存中…':'保存結果を確認できませんでした。'),
   el('p',tx.title+' ／ '+tx.date+' ／ '+(tx.common?'チーム予定':'本人の個人予定')));
  if(tx.phase==='sending')return;
  directPanel311.append(el('p','同じ操作は再送せず、最新の予定を確認してください。'));
  const info=el('p'),out=el('div');info.setAttribute('role','status');
  const live=()=>directAllowed311(tx)&&directPending311()===tx&&out.isConnected;
  const close=()=>{
   if(!live())return;
   directSchedulePending311.delete(directKey311);editor.replaceChildren();drawDirectPending311();
   const [y,m]=tx.date.split('-').map(Number);month=new Date(y,m-1,1);day=tx.date;annual=false;loadedYear=null;
   refresh();if(tx.common&&coach){refreshPractice47(team,tx.date,false);loadEvents46();}
  };
  const check=btn('最新の予定を確認',async()=>{
   if(!live()||check.disabled)return;check.disabled=true;out.replaceChildren();info.textContent='最新の予定を取得中…';
   try{
    const dateKey=tx.common?'event_date':'start_date',kindKey=tx.common?'event_type':'kind';
    const q={team_id:'eq.'+team,select:tx.common?'id,team_id,title,event_type,event_date,end_date,start_time,location,cancelled,calendar_location_id,calendar_closure':'id,team_id,athlete_id,title,kind,start_date,end_date,start_time,location',limit:'51',order:'id'};
    if(!tx.common)q.athlete_id='eq.'+tx.athlete;
    if(tx.id)q.id='eq.'+tx.id;
    else{q[dateKey]='eq.'+tx.date;q[kindKey]='eq.'+tx.kind;q.title='eq.'+tx.title;}
    const result=await request('/rest/v1/'+(tx.common?'team_events':'athlete_schedule_entries')+'?'+new URLSearchParams(q));
    if(!live())return;
    if(!Array.isArray(result)||result.length>51||(tx.id&&result.length>1)||new Set(result.map(r=>r?.id)).size!==result.length||
     result.some(r=>!r||typeof r.id!=='string'||!r.id||r.team_id!==team||(!tx.common&&r.athlete_id!==tx.athlete)||
      (tx.id?r.id!==tx.id:r[dateKey]!==tx.date||r[kindKey]!==tx.kind||r.title!==tx.title)||typeof r.title!=='string'||
      typeof r[dateKey]!=='string'||!/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(r[dateKey])||
      ['start_time','location'].some(k=>r[k]!=null&&typeof r[k]!=='string')))throw Error();
    info.textContent='最新の予定を取得しました。保存が確定したことを示すものではありません。';
    out.append(el('p','関連する予定候補：'+result.length+'件'+(result.length===51?'以上':'') ));
    for(const r of result.slice(0,50))out.append(el('p',[r[dateKey],r.start_time?.slice(0,5),r.cancelled?'中止':null,r.title,r.location].filter(Boolean).join(' ／ ')));
    if(!result.length)out.append(el('p','一致する候補がありません。必要な場合は予定を開き直してください。'));
    out.append(btn('確認して閉じる（再送しない）',close));
   }catch{if(live()){out.replaceChildren();info.textContent='最新の予定を取得できませんでした。もう一度確認してください。';}}
   finally{check.disabled=false;}
  });
  const discard=btn('確認できない場合は入力を閉じる',()=>{
   if(live()&&!check.disabled&&confirm('保存結果は未確認です。入力を閉じますか？ 同じ操作は再送されません。'))close();
  });
  directPanel311.append(check,info,out,discard);
 }
 directSchedulePaint311=drawDirectPending311;""")
swap("if(!current()||create.hidden)return;\n  if(coach&&eventRosterPending186.has(team))","if(!current()||create.hidden||directGuard311())return;\n  if(coach&&eventRosterPending186.has(team))")
swap("view.replaceChildren(controls,person.wrap,filter.wrap,nav,create,message,rosterRecover186,editor,display,details,meetOverview243);","view.replaceChildren(controls,person.wrap,filter.wrap,nav,create,message,rosterRecover186,directPanel311,editor,display,details,meetOverview243);drawDirectPending311();")
swap(""" async function remove(row){
  if(!confirm(row.common?'このチーム予定を中止しますか？':'この個人予定を削除しますか？'))return;
  try{
   const result=await request('/rest/v1/'+(row.common?'team_events':'athlete_schedule_entries')+'?'+new URLSearchParams({id:'eq.'+row.id,team_id:'eq.'+team,select:'id'}),row.common
    ?{method:'PATCH',prefer:'return=representation',body:JSON.stringify({cancelled:true})}:{method:'DELETE',prefer:'return=representation'});
   if(!current())return;if(result?.length!==1)throw Error();
   editor.replaceChildren();loadedYear=null;await refresh();
   if(row.common&&current()){refreshPractice47(team,row.start_date,false);loadEvents46();}
  }catch(e){if(current())message.textContent='変更を確認できませんでした。';}
 }""",""" async function remove(row){
  if(!current()||directGuard311()||(row.common?!coach:!editable.some(a=>a.id===row.athlete_id)))return;
  if(!confirm(row.common?'このチーム予定を中止しますか？':'この個人予定を削除しますか？'))return;
  const tx={common:!!row.common,athlete:row.athlete_id,id:row.id,title:row.title,date:row.start_date,kind:row.kind,phase:'sending'};
  directSchedulePending311.set(directKey311,tx);drawDirectPending311();
  try{
   const result=await request('/rest/v1/'+(row.common?'team_events':'athlete_schedule_entries')+'?'+new URLSearchParams({id:'eq.'+row.id,team_id:'eq.'+team,select:'id'}),row.common
    ?{method:'PATCH',prefer:'return=representation',body:JSON.stringify({cancelled:true})}:{method:'DELETE',prefer:'return=representation'});
   if(!Array.isArray(result)||result.length!==1||result[0]?.id!==row.id)throw Error();
   if(directPending311()===tx)directSchedulePending311.delete(directKey311);
   if(!current())return;
   editor.replaceChildren();loadedYear=null;await refresh();
   if(row.common&&current()){refreshPractice47(team,row.start_date,false);loadEvents46();}
  }catch(e){
   if(directPending311()===tx){if(directScheduleRejected311(e))directSchedulePending311.delete(directKey311);else tx.phase='unknown';}
   if(current())message.textContent='変更を確認できませんでした。';
  }finally{directSchedulePaint311?.();if(current()&&directPending311()===tx&&tx.phase==='unknown')directPanel311.scrollIntoView({block:'center'});}
 }""")
swap("function edit(row,quick=false,race=false,draftRef=null,raceAthlete202=null){\n  const form=", "function edit(row,quick=false,race=false,draftRef=null,raceAthlete202=null){\n  if(!current()||directGuard311())return;\n  const form=")
swap("e.preventDefault();if(save.disabled||!current())return;\n   const common=source.select.value==='team'", "e.preventDefault();if(save.disabled||!current()||directGuard311())return;\n   const common=source.select.value==='team'")
swap("   save.disabled=true;\n   try{\n    if(draftRef)", "   save.disabled=true;let tx311=null;\n   try{\n    if(draftRef)")
swap("""    const query=row?{id:'eq.'+row.id,team_id:'eq.'+team,select:'id'}:{select:'id'};
    const result=await request('/rest/v1/'+(common?'team_events':'athlete_schedule_entries')+'?'+new URLSearchParams(query),
     {method:row?'PATCH':'POST',prefer:'return=representation',body:JSON.stringify(data)});
    if(!current()||!form.isConnected)return;if(result?.length!==1)throw Error();""","""    if(!current()||!form.isConnected||directGuard311())return;
    tx311={common,athlete:row?.athlete_id||data.athlete_id,id:row?.id||null,title:data.title,date:common?data.event_date:data.start_date,kind:common?data.event_type:data.kind,phase:'sending'};
    directSchedulePending311.set(directKey311,tx311);form.inert=true;drawDirectPending311();
    const query=row?{id:'eq.'+row.id,team_id:'eq.'+team,select:'id'}:{select:'id'};
    const result=await request('/rest/v1/'+(common?'team_events':'athlete_schedule_entries')+'?'+new URLSearchParams(query),
     {method:row?'PATCH':'POST',prefer:'return=representation',body:JSON.stringify(data)});
    if(!Array.isArray(result)||result.length!==1||typeof result[0]?.id!=='string'||!result[0].id||(row&&result[0].id!==row.id))throw Error();
    if(directPending311()===tx311)directSchedulePending311.delete(directKey311);
    if(!current()||!form.isConnected)return;""")
swap("""   }catch(e){if(current()&&form.isConnected)feedback.textContent=e.code==='23505'?'同じ予定がすでに登録されています。':'予定を保存できませんでした。';}
   finally{save.disabled=false;}
  };
 }
 view.raceExisting202""","""   }catch(e){
    if(tx311&&directPending311()===tx311){if(directScheduleRejected311(e))directSchedulePending311.delete(directKey311);else tx311.phase='unknown';}
    if(current()&&form.isConnected)feedback.textContent=tx311&&directPending311()===tx311?'保存結果を確認できませんでした。再送せず最新の予定を確認してください。':e.code==='23505'?'同じ予定がすでに登録されています。':'予定を保存できませんでした。';
   }
   finally{save.disabled=false;if(tx311){form.inert=directPending311()===tx311;directSchedulePaint311?.();if(current()&&directPending311()===tx311&&tx311.phase==='unknown')directPanel311.scrollIntoView({block:'center'});}}
  };
 }
 view.raceExisting202""")
swap('更新310','更新311')
p.write_text(s)
