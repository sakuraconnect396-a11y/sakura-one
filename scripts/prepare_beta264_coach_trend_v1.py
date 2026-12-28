"""Coach diary trend: today's row and exact on-demand detail (β263 base)."""
from pathlib import Path
import hashlib,sys
d=Path(sys.argv[1]);p=d/'index.html';m=d/'diary-trend-v144.mjs'
assert hashlib.sha256(m.read_bytes()).hexdigest()=='d0ffdc5b1ac6a078f611b0b6342122e7d557fc63c5541c018296428e47838752'
h=m.read_text()
def rep(a,b):
 global h
 assert h.count(a)==1,(a[:100],h.count(a))
 h=h.replace(a,b)
rep('export function mountDiaryTrend144(root,{request,team,athlete,user,today,current,role}){','export function mountDiaryTrend144(root,{request,team,athlete,user,today,current,role,renderDetail}){')
rep(" let kind='week',offset=0,seq=0,controller=null,disposed=false;", """ let kind='week',offset=0,seq=0,controller=null,disposed=false,detailSeq=0,detailController=null,selected=null,scrollToday=null;
 const clearDetail=()=>{detailSeq++;detailController?.abort();detailController=null;if(selected){selected.button.setAttribute('aria-expanded','false');selected.panel.remove();selected=null;}};
 const coachDetail=!own&&typeof renderDetail==='function';""")
rep(" const now=b('今週へ',()=>{offset=0;void load();}),reload=b('集計を更新',()=>void load());"," const now=b('今週へ',()=>{if(coachDetail&&kind==='month'&&offset===0&&scrollToday){scrollToday();return;}offset=0;void load();}),reload=b('集計を更新',()=>void load());")
rep("now.textContent=kind==='week'?'今週へ':'今月へ';now.disabled=offset===0;", "now.textContent=kind==='week'?'今週へ':coachDetail&&offset===0?'今日へ':'今月へ';now.disabled=offset===0&&!(coachDetail&&kind==='month'&&scrollToday);")
rep(" const report=(text)=>{content.replaceChildren();status.textContent=text;};", " const report=(text)=>{clearDetail();scrollToday=null;content.replaceChildren();status.textContent=text;};")
rep(" function switchKind(k){if(kind===k)return;kind=k;offset=0;void load();}", " function switchKind(k){if(kind===k){if(coachDetail&&k==='month'&&offset===0&&scrollToday)scrollToday();return;}kind=k;offset=0;void load();}")
rep(" function render(a,p){", """ // Full diary text is read only after a coach selects one recorded day.
 // RLS plus before/after scope checks; a changed session/roster/date cannot
 // display an old response, and no partial or mismatched data is rendered.
 async function showDetail(day,expected,button,row,scroll){
  if(!active()||!coachDetail)return;
  const dayWasOpen=selected?.button===button;
  clearDetail();if(dayWasOpen)return;
  const turn=seq,which=detailSeq,fetcher=new AbortController();detailController=fetcher;
  const panel=el('div');panel.className='trend265-details';panel.dataset.trendDetail=day;panel.setAttribute('role','row');panel.setAttribute('aria-label',day+'の記録の詳細');
  const column=el('div');column.setAttribute('role','cell');const message=el('p','日誌を読み込み中…');message.setAttribute('role','status');column.append(message);panel.append(column);
  row.after(panel);selected={button,panel};button.setAttribute('aria-expanded','true');
  const alive=()=>active()&&turn===seq&&which===detailSeq&&selected?.panel===panel&&!fetcher.signal.aborted;
  const align=()=>{if(alive())scroll.scrollTop=Math.max(0,row.getBoundingClientRect().top-scroll.getBoundingClientRect().top+scroll.scrollTop-scroll.clientTop);};
  align();
  try{
   await verify(fetcher.signal,alive);
   const result=[],seen=new Set();let previous=null;
   for(let start=0;start<1000;start+=200){
    const page=await call('training_logs',{...scopeParams,log_date:'eq.'+day,select:'id,team_id,athlete_id,log_date,detail,times,distance_km,session_kind,duration_minutes',order:'id.asc',limit:'200',offset:String(start)},fetcher.signal);
    if(!alive())return;
    if(!Array.isArray(page)||page.length>200)throw Error('Invalid detail response');
    for(const item of page){
     if(!item||item.team_id!==team||item.athlete_id!==athlete||item.log_date!==day||typeof item.id!=='string'||!ID.test(item.id)||!expected.has(item.id)||seen.has(item.id)||previous!==null&&item.id<=previous||item.detail!=null&&typeof item.detail!=='string'||item.times!=null&&typeof item.times!=='string')throw Error('Detail scope mismatch');
     previous=item.id;seen.add(item.id);result.push(item);
    }
    if(page.length<200)break;
   }
   if(seen.size!==expected.size)throw Error('Incomplete detail');
   await verify(fetcher.signal,alive);if(!alive())return;
   const order={early:1,morning:2,afternoon:3,evening:4,other:5,rest:6};
   result.sort((a,b)=>(order[a.session_kind]||7)-(order[b.session_kind]||7)||a.id.localeCompare(b.id));
   const rendered=result.map((item,i)=>renderDetail(item,i,result.length));
   if(!alive())return;
   message.textContent=day.replace(/-/g,'/')+'の練習日誌（'+result.length+'件）';
   column.append(...rendered);
  }catch{if(alive()){column.replaceChildren(message);message.textContent='日誌の詳細を取得できませんでした。集計を更新してから、もう一度お試しください。';}}
  finally{if(which===detailSeq)detailController=null;}
 }
 function render(a,p,logs){""")
rep("  if(!a.count){content.append(el('p','この期間の日誌はありません。'));return;}","  if(!a.count){content.append(el('p','この期間の日誌はありません。'));if(!(coachDetail&&kind==='month'&&offset===0))return;}")
rep("  if(a.fatigueUnavailable)content.append(el('p','疲労度は取得できませんでした。集計を更新してください。'));", """  if(a.fatigueUnavailable)content.append(el('p','疲労度は取得できませんでした。集計を更新してください。'));
  if(coachDetail)content.append(el('p','記録のある日付をタップすると、その日の練習日誌の詳細を確認できます。'));
  const sessionsByDay=new Map();
  if(coachDetail)for(const log of logs){if(!sessionsByDay.has(log.log_date))sessionsByDay.set(log.log_date,new Set());sessionsByDay.get(log.log_date).add(log.id);}""")
rep("row.append(when,dist,fat);scroll.append(row);", """if(coachDetail){
    const label=when.textContent+(d.date===today?' 今日':'');
    if(d.count){
     const detail=b(label,()=>void showDetail(d.date,sessionsByDay.get(d.date),detail,row,scroll));detail.className='trend265-day-button';detail.setAttribute('aria-label',label+' 日誌の詳細 '+d.count+'件');detail.setAttribute('aria-expanded','false');
     when.replaceChildren(detail);row.classList.add('trend265-tappable');row.onclick=e=>{if(!e.target.closest('button'))detail.click();};
    }else when.textContent=label;
    if(d.date===today)row.dataset.trendToday265='true';
   }
   row.append(when,dist,fat);scroll.append(row);""")
rep("  content.append(grid);\n }", """  content.append(grid);
  if(coachDetail&&kind==='month'&&offset===0){
   const todayRow=scroll.querySelector('[data-trend-today265]');
   if(todayRow){scrollToday=()=>{if(!active()||!todayRow.isConnected)return;const box=scroll.getBoundingClientRect(),r=todayRow.getBoundingClientRect();scroll.scrollTop=Math.max(0,r.top-box.top+scroll.scrollTop-scroll.clientTop-(scroll.clientHeight-r.height)/2);};scrollToday();}
   sync();
  }
 }""")
rep("render(result,p);","render(result,p,logs);")
(d/'coach-diary-trend-v265.mjs').write_text(h)
x=p.read_text()
old="   void import('./diary-trend-v144.mjs').then(({mountDiaryTrend144})=>{\n    if(current())view.trend=mountDiaryTrend144(trend,{request,team,athlete:athlete.id,user:uid,today:trainingToday039(),current,role:'coach'});"
new="""   void import('./coach-diary-trend-v265.mjs').then(({mountDiaryTrend144})=>{
    if(current())view.trend=mountDiaryTrend144(trend,{request,team,athlete:athlete.id,user:uid,today:trainingToday039(),current,role:'coach',renderDetail:(row,i,total)=>{const item=calendarDiaryEntryV1({...row,detail:row.detail??'',calendarDetailsV1:true},i,total,athlete.name);item.open=true;return item;}});"""
assert x.count(old)==1
x=x.replace(old,new)
css="""/* β265 coach monthly list: scoped date detail, not a new history or editor */
.trend143 .trend265-day-button{display:block;min-height:44px;width:100%;padding:4px 2px;text-align:left;border:0;background:transparent;color:#841b48;font:inherit;font-weight:700;text-decoration:underline;text-underline-offset:3px;overflow-wrap:anywhere}
.trend143 .trend265-day-button:focus-visible{outline:2px solid #841b48;outline-offset:-2px}
.trend143 .trend265-tappable{cursor:pointer}
.trend143 [data-trend-today265]{background:#f7dce8;border-inline-start:3px solid #a10f4c}
.trend143 .trend265-details{min-width:0;padding:6px;border-bottom:1px solid #e7dbe2;background:#fff2f7;overflow-wrap:anywhere}
.trend143 .trend265-details .diary-calendar-entry-v1{margin:6px 0;max-width:100%;min-width:0;overflow-wrap:anywhere;white-space:normal}
.trend143 .trend265-details .diary-calendar-entry-v1 p{white-space:pre-wrap;overflow-wrap:anywhere}
"""
anchor='.trend143-kind,.trend143-actions{'
assert x.count(anchor)==1
x=x.replace(anchor,css+anchor)
p.write_text(x)
