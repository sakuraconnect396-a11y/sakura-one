"""Prevent blind resending of an uncertain bulk/copy/repeat planner write."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='345467275798aa74a196e18f27693ed3718cfd156f5df669add7e5aaf56c8115'
s=p.read_text()
def swap(a,b):
 global s
 assert s.count(a)==1,a[:120]
 s=s.replace(a,b)
swap("function reset(){clearSetup259();","function reset(){plannerPending310.clear();plannerPending310Paint=null;clearSetup259();")
swap("function plannerTools120({team,locations,current,editor,nav,details,filter,getDate,create,edit,changed}){","""// Login-memory only. Do not repeat an uncertain planner mutation after changing views.
const plannerPending310=new Map();
let plannerPending310Paint=null;
function plannerTools120({team,locations,current,editor,nav,details,filter,getDate,create,edit,changed}){""")
swap("const bar=el('div'),status=el('p'),draftButton=btn('未公開の予定',()=>manage(true));","const bar=el('div'),status=el('p'),draftButton=btn('未公開の予定',()=>manage(true)),pendingPanel310=el('section');")
swap("let generation=0,loaded='',items=[],busy=false;","""let generation=0,loaded='',items=[],busy=false;
 pendingPanel310.dataset.plannerPending310='';pendingPanel310.className='planner-pending310';pendingPanel310.style.cssText='border:1px solid #d7ab55;background:#fff7e0;border-radius:12px;padding:12px;margin:10px 0;overflow-wrap:anywhere';pendingPanel310.hidden=true;
 const pending310=()=>plannerPending310.get(team);
 function renderPending310(){
  if(!active())return;
  const tx=pending310();
  pendingPanel310.replaceChildren();pendingPanel310.hidden=!tx;bar.inert=!!tx;editor.inert=!!tx||busy;
  if(!tx)return;
  pendingPanel310.append(el('h3',tx.phase==='sending'?'予定を保存中…':'保存結果を確認できませんでした。'));
  if(tx.phase==='sending')return;
  const caption=teamNotesMembership052.find(m=>m.role==='coach'&&m.teams?.id===tx.dest)?.teams?.name||'登録先チーム';
  pendingPanel310.append(el('p',tx.changes.length+'件 ／ '+caption+' ／ '+tx.lo+'〜'+tx.hi),
   el('p','同じ操作を再送せず、最新の予定を確認してください。入力中の内容は確認後に閉じます。'));
  const output=el('div'),info=el('p');info.setAttribute('role','status');
  const check=btn('最新の予定を確認',async()=>{
   if(!active()||pending310()!==tx||check.disabled)return;
   check.disabled=true;output.replaceChildren();info.textContent='最新の予定を取得中…';
   const live=()=>active()&&pending310()===tx&&output.isConnected&&teamNotesMembership052.some(m=>m.role==='coach'&&m.teams?.id===tx.dest);
   try{
    if(!live())throw Error();
    const rows=await read(tx.dest,tx.lo,tx.hi);
    if(!live())return;
    if(!Array.isArray(rows)||new Set(rows.map(r=>JSON.stringify([r?.origin,r?.id]))).size!==rows.length||
      rows.some(r=>!r||typeof r.id!=='string'||!r.id||!['event','draft','menu','publishedMenu'].includes(r.origin)||
        !r.payload||!/^\\d{4}-\\d{2}-\\d{2}$/.test(r.payload.event_date)||r.payload.event_date>tx.hi||(r.payload.end_date!=null&&!/^\\d{4}-\\d{2}-\\d{2}$/.test(r.payload.end_date))||
        (r.payload.end_date||r.payload.event_date)<tx.lo||['title','location','start_time'].some(k=>r.payload[k]!=null&&typeof r.payload[k]!=='string')))throw Error();
    const relevant=rows.filter(r=>tx.changes.some(c=>c.id&&c.id===r.id||
      c.payload&&c.payload.event_date===r.payload.event_date&&c.payload.title===r.payload.title&&
      (c.payload.calendar_location_id||null)===(r.payload.calendar_location_id||null)));
    info.textContent='最新の予定を取得しました。保存が確定したことを示すものではありません。';
    output.append(el('p','今回の操作に関連する予定候補：'+relevant.length+'件'));
    const list=el('div'),more=btn('さらに50件を表示',()=>draw());let shown=0;
    function draw(){
     for(const r of relevant.slice(shown,shown+50)){
      const q=r.payload;list.append(el('p',[q.event_date,(q.start_time||'').slice(0,5),q.title||'予定',draft(r)?'未公開':'公開済み',q.location].filter(Boolean).join(' ／ ')));
     }
     shown+=50;more.hidden=shown>=relevant.length;
    }
    if(!relevant.length)list.append(el('p','取得した一覧に一致する候補がありません。必要な場合は予定を開き直してください。'));
    output.append(list,more);draw();
    output.append(btn('確認して閉じる（再送しない）',()=>{
     if(!live())return;
     plannerPending310.delete(team);editor.replaceChildren();clear();renderPending310();
     changed(tx.dest===team?tx.lo:getDate());count(true);
    }));
   }catch{if(active()&&pending310()===tx&&output.isConnected){output.replaceChildren();info.textContent='最新の予定を取得できませんでした。もう一度確認してください。';}}
   finally{check.disabled=false;}
  });
  const closeUnknown=btn('確認できない場合は入力を閉じる',()=>{
   if(!active()||pending310()!==tx||check.disabled)return;
   if(!confirm('保存結果は未確認です。入力を閉じますか？ 同じ操作は再送されません。新しい操作の前に現在の予定を確認してください。'))return;
   plannerPending310.delete(team);editor.replaceChildren();clear();renderPending310();changed(getDate());count(true);
  });
  pendingPanel310.append(check,info,output,closeUnknown);
 }
 plannerPending310Paint=renderPending310;""")
swap(""" async function save(changes,dest,feedback,repeating=false){
  if(!active()||busy||!feedback.isConnected)return;
  if(!changes.length)fail('対象の予定を選んでください。');
  if(changes.length>500)fail('500件以内に分けてください。');
  busy=true;editor.inert=true;note(feedback,'保存中…');
  try{
   const n=await rpc('write',{t:team,dest,changes,repeating});
   if(n!==changes.length)throw Error();
   if(!active())return;
   editor.replaceChildren();clear();
   const date=dest===team&&changes[0].payload?.event_date||getDate();
   changed(date);count(true);
   status.textContent=n+'件を保存しました。'+(dest!==team?'対象チームで確認できます。':'');
   status.scrollIntoView({block:'center'});
  }catch(e){if(active())note(feedback,message(e));}
  finally{busy=false;editor.inert=false;}
 }""",""" async function save(changes,dest,feedback,repeating=false,original310=[]){
  if(!active()||busy||!feedback.isConnected)return;
  if(pending310()){renderPending310();return;}
  if(!changes.length)fail('対象の予定を選んでください。');
  if(changes.length>500)fail('500件以内に分けてください。');
  const dates310=[...changes.map(c=>c.payload),...original310].filter(Boolean).flatMap(q=>[q.event_date,q.end_date]).filter(d=>typeof d==='string'&&/^\\d{4}-\\d{2}-\\d{2}$/.test(d)).sort();
  const tx={dest,changes,lo:dates310[0]||D.first(getDate()),hi:dates310.at(-1)||D.last(getDate()),phase:'sending'};
  plannerPending310.set(team,tx);
  busy=true;editor.inert=true;note(feedback,'保存中…');renderPending310();
  try{
   const n=await rpc('write',{t:team,dest,changes,repeating});
   if(n!==changes.length)throw Error();
   if(pending310()===tx)plannerPending310.delete(team);
   if(!active())return;
   editor.replaceChildren();clear();
   const date=dest===team&&changes[0].payload?.event_date||getDate();
   changed(date);count(true);
   status.textContent=n+'件を保存しました。'+(dest!==team?'対象チームで確認できます。':'');
   status.scrollIntoView({block:'center'});
  }catch(e){
   if(pending310()!==tx)return;
   if(e?.isAccessError||['23505','23503','40001','42501'].includes(e?.code)){
    plannerPending310.delete(team);if(active())note(feedback,message(e));
   }else{
    tx.phase='unknown';if(active())note(feedback,'保存結果を確認できませんでした。再送せず、最新の予定を確認してください。');
   }
  }
  finally{busy=false;editor.inert=!!pending310();plannerPending310Paint?.();if(active()&&pending310()===tx&&tx.phase==='unknown')pendingPanel310.scrollIntoView({block:'center'});}
 }""")
swap("await save(changes,dest.value,feedback);","await save(changes,dest.value,feedback,false,[...rows.values()].filter(r=>changes.some(c=>c.id===r.id)).map(r=>r.payload));")
swap("nav.before(bar,extras,status);","nav.before(bar,extras,status,pendingPanel310);renderPending310();")
swap("更新309","更新310")
p.write_text(s)
