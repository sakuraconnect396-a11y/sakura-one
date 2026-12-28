"""Reconcile read receipts from the athlete's direct diary view with the unread inbox."""
import sys,hashlib
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='6aa3f0597e08414ff5ebe252ad21299f0e9316bf5879c78bde29cd8c642a7513'
s=p.read_text()
def swap(a,b):
 global s
 assert s.count(a)==1, a[:120]
 s=s.replace(a,b)
swap("const commentPending133=new Set();","const commentPending133=new Set();\nlet diaryCommentReceipt309=null;")
swap("diaryCommentGeneration133++;commentPending133.clear();","diaryCommentGeneration133++;commentPending133.clear();diaryCommentReceipt309=null;")
swap("if(!enabled)return;\n const alive=()=>session===token&&user===uid&&generation===diaryCommentGeneration133", "diaryCommentReceipt309=null;\n if(!enabled)return;\n const alive=()=>session===token&&user===uid&&generation===diaryCommentGeneration133")
swap("let items=[],limited=false,extraUnread290=0,displayLimit290=10;\n function draw(){","""let items=[],limited=false,extraUnread290=0,displayLimit290=10,loaded309=false;
 const directReceipts309=new Set();
 const receiptKey309=(a,row)=>JSON.stringify([a.team,a.id,row.id]);
 diaryCommentReceipt309=(team,athlete,id)=>{
  if(!alive())return;
  directReceipts309.add(JSON.stringify([team,athlete,id]));
  if(loaded309)draw();
 };
 function draw(){""")
swap("const unread=items.filter(({row})=>!read(row));","const unread=items.filter(({a,row})=>!read(row)&&!directReceipts309.has(receiptKey309(a,row)));")
swap("items.sort((x,y)=>Date.parse(y.row.created_at)-Date.parse(x.row.created_at));draw();","items.sort((x,y)=>Date.parse(y.row.created_at)-Date.parse(x.row.created_at));loaded309=true;draw();")
swap(""" let generation=0;
 async function load(){
  if(memberReply226""",""" let generation=0,receiptObserver309=null;
 const clearObserver309=()=>{receiptObserver309?.disconnect();receiptObserver309=null;};
 async function load(){
  if(memberReply226""")
swap("""  const g=++generation;
  const active=()=>current()&&replyScope226()&&panel.open&&g===generation;
  body.textContent='取得中…';
  try{
   const rows=await scheduleRows037('staff_feedback_040',{...filters,select:'id,author,body,created_at,edited_at,feedback_receipts_040(reader,read_at)',order:'created_at,id'});
   if(!active())return;
   body.replaceChildren();""","""  const g=++generation;
  const active=()=>current()&&replyScope226()&&panel.open&&g===generation;
  clearObserver309();body.textContent='取得中…';
  try{
   const select309=(memberReply226?'id,team_id,athlete_id,log_id,':'id,')+'author,body,created_at,edited_at,feedback_receipts_040(reader,read_at)';
   const scoped309=row=>row&&typeof row.id==='string'&&/^[a-z0-9-]+$/.test(row.id)&&row.team_id===team&&row.athlete_id===athlete&&row.log_id===logId&&typeof row.author==='string'&&typeof row.body==='string'&&Number.isFinite(Date.parse(row.created_at))&&Array.isArray(row.feedback_receipts_040);
   const rows=await scheduleRows037('staff_feedback_040',{...filters,select:select309,order:'created_at,id'},active);
   if(!active())return;
   if(memberReply226&&(new Set(rows.map(row=>row.id)).size!==rows.length||rows.some(row=>!scoped309(row))))throw Error('コメントの範囲が一致しません');
   body.replaceChildren();
   const viewActions309=new Map();
   if(memberReply226&&typeof IntersectionObserver==='function')receiptObserver309=new IntersectionObserver(entries=>{
    for(const entry of entries)if(entry.isIntersecting&&entry.intersectionRatio>0&&active()&&document.visibilityState==='visible'){
     const action=viewActions309.get(entry.target);receiptObserver309?.unobserve(entry.target);viewActions309.delete(entry.target);action?.();
    }
   });""")
swap("""    card.append(scheduleElement037('small',(own?'自分':'相手')+' ／ '+new Date(row.created_at).toLocaleString('ja-JP')+(row.edited_at?' ／ 編集済み':'')),scheduleElement037('p',row.body));
    const mark=row.feedback_receipts_040||[];
    card.append(scheduleElement037('p',mark.length?'既読 '+mark.length+'件':'未読'));
    if(!own&&!mark.some(m=>m.reader===uid)){""","""    const content309=scheduleElement037('p',row.body);
    card.append(scheduleElement037('small',(own?'自分':'相手')+' ／ '+new Date(row.created_at).toLocaleString('ja-JP')+(row.edited_at?' ／ 編集済み':'')),content309);
    const mark=row.feedback_receipts_040||[];
    const seen309=mark.some(m=>m.reader===uid),receiptStatus309=scheduleElement037('p',mark.length?'既読 '+mark.length+'件':'未読');
    card.append(receiptStatus309);
    if(memberReply226&&!own){
     const key309=JSON.stringify([team,athlete,row.id]);
     if(seen309){commentPending133.delete(key309);diaryCommentReceipt309?.(team,athlete,row.id);}
     else{
      let busy309=false;
      const feedback309=scheduleElement037('p');feedback309.setAttribute('role','status');
      const read309=scheduleButton037('既読にする',mark309),check309=scheduleButton037('既読の状態を確認',verify309);
      read309.disabled=commentPending133.has(key309);check309.hidden=!read309.disabled;
      if(read309.disabled)feedback309.textContent='既読の保存状況を確認してください。';
      function confirmed309(result){
       commentPending133.delete(key309);receiptStatus309.textContent='既読 '+result.feedback_receipts_040.length+'件';
       read309.hidden=check309.hidden=true;feedback309.textContent='';diaryCommentReceipt309?.(team,athlete,row.id);
      }
      async function verify309(){
       if(!active()||busy309)return;busy309=true;read309.disabled=check309.disabled=true;
       try{
        const result=await request('/rest/v1/staff_feedback_040?'+new URLSearchParams({...filters,id:'eq.'+row.id,select:select309,limit:'2'}));
        if(!active())return;
        if(!Array.isArray(result)||result.length!==1||!scoped309(result[0])||result[0].id!==row.id||result[0].author!==row.author)throw Error('コメントが一致しません');
        if(result[0].feedback_receipts_040.some(m=>m.reader===uid))confirmed309(result[0]);
        else{check309.hidden=false;feedback309.textContent='既読を確認できません。もう一度状態を確認してください。';}
       }catch{if(active()){check309.hidden=false;feedback309.textContent='既読の状態を取得できませんでした。';}}
       finally{busy309=false;check309.disabled=false;}
      }
      async function mark309(){
       if(!active()||busy309||commentPending133.has(key309))return;
       commentPending133.add(key309);busy309=true;read309.disabled=true;check309.hidden=false;check309.disabled=true;feedback309.textContent='既読を保存中…';
       try{await developmentWrite038('feedback_receipts_040',{message_id:row.id});}
       catch(e){if(e?.isAccessError&&e.code!=='23505'){if(active())feedback309.textContent='既読を保存できませんでした。';busy309=false;check309.disabled=false;return;}}
       busy309=false;if(active())await verify309();
      }
      card.append(read309,check309,feedback309);
      if(!read309.disabled){
       content309.addEventListener('click',mark309);
       viewActions309.set(content309,mark309);receiptObserver309?.observe(content309);
      }
     }
    }else if(!own&&!mark.some(m=>m.reader===uid)){""")
swap("panel.ontoggle=()=>{if(optionalCoach&&body.querySelector('[data-coach-comment-v1]'))return;if(memberReply226&&draftBusy226()&&replyScope226()&&current())return;if(panel.open)load();else{generation++;body.replaceChildren();}};", "panel.ontoggle=()=>{if(optionalCoach&&body.querySelector('[data-coach-comment-v1]'))return;if(memberReply226&&draftBusy226()&&replyScope226()&&current())return;if(panel.open)load();else{generation++;clearObserver309();body.replaceChildren();}};")
swap('更新308','更新309')
p.write_text(s)
