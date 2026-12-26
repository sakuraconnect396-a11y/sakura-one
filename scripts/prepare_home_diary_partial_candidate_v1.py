"""Local candidate only: preserve verified home diary and holiday data across independent team reads."""
from pathlib import Path
import sys,hashlib
assert len(sys.argv)==3
src,out=map(Path,sys.argv[1:])
raw=src.read_bytes()
assert hashlib.sha256(raw).hexdigest() in {
 'c84a5bc34efd02c5f01a120ab10846b76970d650bf980250d2b187c5ed3c83b1', # Sites232
 'c779b00a2733e466310799306154ad1b7c9b4b3224003dab480139e9cd55806c', # Sites233
 '2cb0dea9c46e372f9b17bc8a606c899ad4c61150794fad5ad70c89dda6fb16cd', # exact Sites233 with diary deletion candidate
 'ed023b8ae7b4b512860570b23696e257dc5ebf2eee74d42bf756a700b6fbd3c3', # exact Sites234 with diary deletion candidate
},'Exact allowlisted source required; rebase newer sources explicitly.'
s=raw.decode()
def replace(old,new):
 global s
 assert s.count(old)==1,old[:100]
 s=s.replace(old,new)
replace(""" const sessions=Promise.all(sources.map(async src=>{
  const logs=await monthLogs93(src.team,src.id,first,valid);
  return logs.map(row=>{
   const same=logs.filter(r=>r.log_date===row.log_date);
   const {kind,body}=readDiary98(row.detail);
   return {training_date:row.log_date,practice:true,diary:true,ownDiary:src.own,detail:[src.name,sessionTitle93(row,same.indexOf(row),same.length),kind,body].filter(Boolean).join(' ／ ')};
  });
 })).then(groups=>groups.flat()).catch(()=>null);""",""" // A separate scoped read per team/profile; one unavailable team must
 // neither erase another team's verified records nor be counted as zero.
 const sessions=Promise.all(sources.map(async src=>{
  try{
   const logs=await monthLogs93(src.team,src.id,first,valid);
   const rows=logs.map(row=>{
    const same=logs.filter(r=>r.log_date===row.log_date);
    const {kind,body}=readDiary98(row.detail);
    return {training_date:row.log_date,practice:true,diary:true,ownDiary:src.own,detail:[src.name,sessionTitle93(row,same.indexOf(row),same.length),kind,body].filter(Boolean).join(' ／ ')};
   });
   return {src,rows,failed:false};
  }catch{return {src,rows:[],failed:true};}
 })).then(groups=>({rows:groups.flatMap(g=>g.rows),missing:groups.filter(g=>g.failed).map(g=>g.src)}));""")
replace(""" if(todayMonth&&ownSources)sessions.then(rows=>{
  if(!valid())return;
  if(!rows){updateHomeQuickStatusV1('diary','今日の記録を取得できませんでした');return;}
  const count=rows.filter(r=>r.ownDiary&&r.training_date===today).length;
  updateHomeQuickStatusV1('diary',count?'今日の記録 '+count+'件':'今日の記録はまだありません');
 });""",""" if(todayMonth&&ownSources)sessions.then(({rows,missing})=>{
  if(!valid())return;
  const count=rows.filter(r=>r.ownDiary&&r.training_date===today).length;
  const missingOwn=missing.filter(src=>src.own).length,ownCount=sources.filter(src=>src.own).length;
  if(missingOwn===ownCount){updateHomeQuickStatusV1('diary','今日の記録を取得できませんでした');return;}
  if(missingOwn){updateHomeQuickStatusV1('diary','確認できた今日の記録 '+count+'件（一部未取得）');return;}
  updateHomeQuickStatusV1('diary',count?'今日の記録 '+count+'件':'今日の記録はまだありません');
 });""")
replace(" if(!Array.isArray(diaries))missingHomeSources224.push(['練習日誌','日誌を再取得']);"," if(diaries.missing.length)missingHomeSources224.push(['練習日誌','日誌を再取得']);")
replace("""  showRetry(menus,missingHomeSources224.map(([name])=>name).join('・')+'を取得できませんでした。',missingHomeSources224.length===1?missingHomeSources224[0][1]:'再取得',loadMenus);
 }
 const rows=(Array.isArray(published)?published:[]).filter(homeAllowed).concat((Array.isArray(practices)?practices:[]).filter(r=>homeAllowed(r.event)),Array.isArray(diaries)?diaries:[]).sort((a,b)=>a.training_date.localeCompare(b.training_date));""","""  showRetry(menus,missingHomeSources224.map(([name])=>name).join('・')+'を取得できませんでした。',missingHomeSources224.length===1?missingHomeSources224[0][1]:'再取得',loadMenus);
  if(diaries.missing.length&&sources.length>1){
   const failedTeams=[...new Set(diaries.missing.map(src=>src.team))].map(id=>teamNotesMembership052.find(m=>m.teams?.id===id)?.teams?.name||'所属チーム');
   const detail=scheduleElement037('p','日誌を取得できなかったチーム：'+failedTeams.join(' ／ '));
   detail.style.overflowWrap='anywhere';menus.append(detail);
  }
 }
 const rows=(Array.isArray(published)?published:[]).filter(homeAllowed).concat((Array.isArray(practices)?practices:[]).filter(r=>homeAllowed(r.event)),diaries.rows).sort((a,b)=>a.training_date.localeCompare(b.training_date));""")
replace("""  try{
   const children=[...$('member22').querySelectorAll('[data-parent-athlete]')].flatMap(el=>el.linkedChildren114||[]);
   const teams=[...new Set(children.map(c=>c.team))];
   for(const id of teams){
    const [breaks,links,sites]=await Promise.all([
     scheduleRows037('team_events',{team_id:'eq.'+id,calendar_closure:'eq.true',cancelled:'eq.false',or:attendanceOnOrAfterV1(today),select:'id,title,event_date,end_date,calendar_location_id,calendar_closure',order:'event_date,id'},current),
     scheduleRows037('athlete_locations',{team_id:'eq.'+id,select:'athlete_id,location_id',order:'athlete_id,location_id'},current),
     scheduleRows037('team_locations',{team_id:'eq.'+id,select:'id,name,is_active,practice_days',order:'name,id'},current)
    ]);
    if(!current())return;
    for(const b of breaks){
     if(!b.calendar_closure||b.calendar_location_id&&!links.some(l=>l.location_id===b.calendar_location_id&&children.some(c=>c.team===id&&c.id===l.athlete_id)))continue;
     const name=sites.find(l=>l.id===b.calendar_location_id)?.name||'全拠点';
     const notice=scheduleElement037('p',b.title+' ／ '+name+'　'+b.event_date+(b.end_date&&b.end_date!==b.event_date?' 〜 '+b.end_date:''));
     notice.className='break100';card.append(notice);
    }
   }
   if(!card.querySelector('.break100'))card.hidden=true;
  }catch{if(current())showRetry(card,'休みのお知らせを取得できませんでした。','再取得',loadHome45);}""","""  const children=[...$('member22').querySelectorAll('[data-parent-athlete]')].flatMap(el=>el.linkedChildren114||[]);
  const teams=[...new Set(children.map(c=>c.team))],failed=[];
  const teamLabel=id=>teamNotesMembership052.find(m=>m.role==='parent'&&m.teams?.id===id)?.teams?.name||'所属チーム';
  // Independent team reads. Never reuse stale notices on retry or expose
  // a team's closures unless its related location lookup also succeeded.
  for(const id of teams){
   if(!current())return;
   try{
    const [breaks,links,sites]=await Promise.all([
     scheduleRows037('team_events',{team_id:'eq.'+id,calendar_closure:'eq.true',cancelled:'eq.false',or:attendanceOnOrAfterV1(today),select:'id,title,event_date,end_date,calendar_location_id,calendar_closure',order:'event_date,id'},current),
     scheduleRows037('athlete_locations',{team_id:'eq.'+id,select:'athlete_id,location_id',order:'athlete_id,location_id'},current),
     scheduleRows037('team_locations',{team_id:'eq.'+id,select:'id,name,is_active,practice_days',order:'name,id'},current)
    ]);
    if(!current())return;
    const notices=[];
    for(const b of breaks){
     if(!b.calendar_closure||b.calendar_location_id&&!links.some(l=>l.location_id===b.calendar_location_id&&children.some(c=>c.team===id&&c.id===l.athlete_id)))continue;
     const name=sites.find(l=>l.id===b.calendar_location_id)?.name||'全拠点';
     const notice=scheduleElement037('p',(teams.length>1?teamLabel(id)+' ／ ':'')+b.title+' ／ '+name+'　'+b.event_date+(b.end_date&&b.end_date!==b.event_date?' 〜 '+b.end_date:''));
     notice.className='break100';notice.style.overflowWrap='anywhere';notices.push(notice);
    }
    card.append(...notices);
   }catch{if(!current())return;failed.push(id);}
  }
  if(!current())return;
  if(failed.length){
   const warning=scheduleElement037('div');card.append(warning);
   showRetry(warning,'休みのお知らせを取得できませんでした。','再取得',loadHome45);
   if(teams.length>1){
    const names=scheduleElement037('p','未取得：'+failed.map(teamLabel).join(' ／ '));names.style.overflowWrap='anywhere';warning.append(names);
    if(card.querySelector('.break100'))warning.append(scheduleElement037('p','取得できたチームのお知らせのみ表示しています。'));
   }
  }else if(!card.querySelector('.break100'))card.hidden=true;""")
out.write_text(s)
print(hashlib.sha256(out.read_bytes()).hexdigest())
