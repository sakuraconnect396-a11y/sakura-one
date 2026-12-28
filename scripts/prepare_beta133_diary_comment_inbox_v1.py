"""Beta132 -> beta133: athlete-only read receipt inbox and direct diary detail."""
from pathlib import Path
import sys,hashlib
d=Path(sys.argv[1])/'dist';i=d/'index.html';w=d/'sw.js'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(i)=='3f09d8082dc1936aa37165579826f5a5854dd593e9ac4ee2f933f277809bee1c'
assert sha(w)=='536cc417102ebbd8970037d66f86272c46b790530befb9a9fe682259f0f208d3'
s=i.read_text()
def r(a,b):
 global s
 assert s.count(a)==1,(a[:80],s.count(a))
 s=s.replace(a,b)
r('<button type="button" id="chatUnreadHomeV1"', '<button type="button" id="diaryCommentHome133" class="soft" hidden style="min-height:44px;width:100%;margin:8px 0">コーチのコメント</button><button type="button" id="chatUnreadHomeV1"')
r('<details id="development038" class="diary036" hidden>', '''<section id="diaryCommentInbox133" class="item" hidden aria-labelledby="diaryCommentHeading133"><h2 id="diaryCommentHeading133" tabindex="-1">コーチ・スタッフからの日誌コメント</h2><p id="diaryCommentStatus133" role="status"></p><button type="button" class="soft" id="diaryCommentReload133" style="min-height:44px">コメントを更新</button><div id="diaryCommentList133"></div><div id="diaryCommentDetail133"></div></section><details id="development038" class="diary036" hidden>''')
r('function reset(){clearChatUnreadV1();','function reset(){clearDiaryComments133();clearChatUnreadV1();')
r(' renderRecordQuickV1(tab,coach);',' renderRecordQuickV1(tab,coach);\n showDiaryComments133(tab,coach);')
r('function renderFamilyQuickV1(coach,tab){','''let diaryCommentGeneration133=0;
const commentPending133=new Set();
function clearDiaryComments133(){
 diaryCommentGeneration133++;commentPending133.clear();
 $('diaryCommentHome133').hidden=true;$('diaryCommentInbox133').hidden=true;
 $('diaryCommentList133').replaceChildren();$('diaryCommentDetail133').replaceChildren();$('diaryCommentStatus133').textContent='';
}
function diaryCommentScopes133(){
 return [...new Map([...$('member22').querySelectorAll('.family-diary-v1')].map(el=>el.logSource93).filter(a=>a?.own&&teamNotesMembership052.some(m=>m.role==='athlete'&&m.teams?.id===a.team)).map(a=>[JSON.stringify([a.team,a.id]),a])).values()];
}
function showDiaryComments133(tab,coach){
 const generation=++diaryCommentGeneration133,session=token,user=uid,scopes=diaryCommentScopes133();
 const home=$('diaryCommentHome133'),box=$('diaryCommentInbox133'),status=$('diaryCommentStatus133'),list=$('diaryCommentList133'),detail=$('diaryCommentDetail133');
 const enabled=!!session&&!!user&&!coach&&scopes.length>0&&['home','records'].includes(tab);
 home.hidden=!enabled||tab!=='home';box.hidden=!enabled||tab!=='records';list.replaceChildren();detail.replaceChildren();status.textContent='';
 if(!enabled)return;
 const alive=()=>session===token&&user===uid&&generation===diaryCommentGeneration133&&$('manage45').dataset.cloudTab===tab;
 const validId=v=>typeof v==='string'&&/^[a-z0-9-]+$/.test(v);
 const scoped=(row,a)=>row&&validId(row.id)&&validId(row.log_id)&&validId(row.author)&&row.author!==user&&row.team_id===a.team&&row.athlete_id===a.id&&Number.isFinite(Date.parse(row.created_at))&&Array.isArray(row.feedback_receipts_040);
 const read=row=>row.feedback_receipts_040.some(receipt=>receipt?.reader===user);
 const params=a=>({team_id:'eq.'+a.team,athlete_id:'eq.'+a.id,author:'neq.'+user,log_id:'not.is.null',select:'id,team_id,athlete_id,log_id,author,created_at,feedback_receipts_040(reader)',order:'created_at.desc,id.desc',limit:'101'});
 let detailRevision=0;
 home.textContent='コーチのコメントを確認中…';status.textContent='コメントを確認中…';
 $('diaryCommentReload133').onclick=()=>showDiaryComments133(tab,coach);
 home.onclick=()=>{
  if(!alive())return;chooseCloudTab49('records');
  $('diaryCommentHeading133').focus({preventScroll:true});$('diaryCommentInbox133').scrollIntoView({block:'start'});
 };
 function entryTitle(a,row){
  const teamLabel=teamNotesMembership052.find(m=>m.role==='athlete'&&m.teams?.id===a.team)?.teams?.name||'所属チーム';
  return teamLabel+' ／ '+new Date(row.created_at).toLocaleString('ja-JP',{timeZone:'Asia/Tokyo'});
 }
 function fail(){if(alive()){home.textContent='コーチのコメント（取得できませんでした）';status.textContent='コメントを取得できませんでした。更新して再確認してください。';list.replaceChildren();detail.replaceChildren();}}
 async function openEntry(a,row){
  const revision=++detailRevision;const current=()=>alive()&&revision===detailRevision;
  detail.textContent='日誌とコメントを取得中…';
  const exact={...params(a),id:'eq.'+row.id,log_id:'eq.'+row.log_id,limit:'2',select:'id,team_id,athlete_id,log_id,author,body,created_at,feedback_receipts_040(reader)'};
  async function getComment(){
   const rows=await request('/rest/v1/staff_feedback_040?'+new URLSearchParams(exact));
   if(!Array.isArray(rows)||rows.length!==1||!scoped(rows[0],a)||rows[0].id!==row.id||rows[0].log_id!==row.log_id||typeof rows[0].body!=='string')throw Error('コメントの確認に失敗');
   return rows[0];
  }
  try{
   const [comment,logs]=await Promise.all([getComment(),request('/rest/v1/training_logs?'+new URLSearchParams({team_id:'eq.'+a.team,athlete_id:'eq.'+a.id,id:'eq.'+row.log_id,select:'id,team_id,athlete_id,log_date,detail',limit:'2'}))]);
   if(!current())return;
   if(!Array.isArray(logs)||logs.length!==1||logs[0].team_id!==a.team||logs[0].athlete_id!==a.id||logs[0].id!==row.log_id||!/^\\d{4}-\\d{2}-\\d{2}$/.test(logs[0].log_date)||typeof logs[0].detail!=='string')throw Error('日誌が一致しません');
   const log=logs[0],[menu,feeling]=splitFeeling115(log.detail),parsed=readDiary98(menu),head=scheduleElement037('h3',familyDateLabelV1(log.log_date)+' の練習日誌'),content=scheduleElement037('p',parsed.body),label=scheduleElement037('h4','コーチ・スタッフのコメント'),body=scheduleElement037('p',comment.body),message=scheduleElement037('p');
   head.tabIndex=-1;content.style.whiteSpace=body.style.whiteSpace='pre-wrap';message.setAttribute('role','status');
   if(parsed.kind)content.prepend(diaryTag98(parsed.kind),document.createElement('br'));detail.replaceChildren(head,content);showFeeling115(detail,feeling);detail.append(label,body,message);head.focus({preventScroll:true});head.scrollIntoView({block:'start'});
   const pendingKey=JSON.stringify([a.team,a.id,comment.id]);
   const mark=scheduleButton037('既読にする',async()=>{
    if(!current()||commentPending133.has(pendingKey))return;
    commentPending133.add(pendingKey);mark.disabled=true;check.hidden=false;message.textContent='既読を保存中…';
    try{await developmentWrite038('feedback_receipts_040',{message_id:comment.id});}
    catch(e){if(e?.isAccessError&&e.code!=='23505'){if(current())message.textContent='既読を保存できませんでした。';return;}}
    if(current())verify();
   });
   const check=scheduleButton037('既読の状態を確認',verify);mark.style.minHeight=check.style.minHeight='44px';
   async function verify(){
    if(!current())return;check.disabled=true;
    try{
     const result=await getComment();if(!current())return;
     if(read(result)){commentPending133.delete(pendingKey);message.textContent='既読';mark.hidden=check.hidden=true;row.feedback_receipts_040=result.feedback_receipts_040;draw();}
     else{message.textContent='既読を確認できません。もう一度状態を確認してください。';check.hidden=false;}
    }catch{if(current())message.textContent='既読の状態を取得できませんでした。';}
    finally{check.disabled=false;}
   }
   mark.hidden=read(comment);check.hidden=!commentPending133.has(pendingKey)||read(comment);mark.disabled=commentPending133.has(pendingKey);
   message.textContent=read(comment)?'既読':commentPending133.has(pendingKey)?'既読の保存状況を確認してください。':'未読';
   detail.append(mark,check);
   if(read(comment)){commentPending133.delete(pendingKey);row.feedback_receipts_040=comment.feedback_receipts_040;draw();}
  }catch{if(current())detail.textContent='該当する日誌またはコメントを確認できませんでした。';}
 }
 let items=[],limited=false;
 function draw(){
  if(!alive())return;
  const unread=items.filter(({row})=>!read(row));
  const text=limited?'新着 '+unread.length+'件以上（更新で残りを確認）':unread.length?'新着 '+unread.length+'件':'新着コメントなし';
  home.textContent='コーチのコメント ／ '+text;status.textContent=text;
  list.replaceChildren();
  for(const {a,row} of unread){
   const button=scheduleButton037('未読コメントを確認 ／ '+entryTitle(a,row),()=>openEntry(a,row));
   button.style.minHeight='44px';button.style.width='100%';button.style.margin='4px 0';list.append(button);
  }
  if(!unread.length)list.append(scheduleElement037('p','過去のコメントは各練習日誌から確認できます。'));
  if(limited)list.append(scheduleElement037('p','未読が多数あります。確認後にコメントを更新すると、残りの未読も表示されます。'));
 }
 void Promise.all(scopes.map(async a=>{
  const query=params(a);query.select+=',own_receipt:feedback_receipts_040()';query['own_receipt.reader']='eq.'+user;query.own_receipt='is.null';
  const rows=await request('/rest/v1/staff_feedback_040?'+new URLSearchParams(query));
  if(!Array.isArray(rows)||rows.length>101||new Set(rows.map(r=>r.id)).size!==rows.length||rows.some(row=>!scoped(row,a)||read(row)))throw Error('コメント範囲');
  return {a,rows};
 })).then(result=>{
  if(!alive())return;
  limited=result.some(v=>v.rows.length>100);items=result.flatMap(({a,rows})=>rows.slice(0,100).map(row=>({a,row})));
  items.sort((x,y)=>Date.parse(y.row.created_at)-Date.parse(x.row.created_at));draw();
 }).catch(fail);
}
function renderFamilyQuickV1(coach,tab){''')
r('β版 0.52（更新132）','β版 0.52（更新133）')
i.write_text(s);sw=w.read_text();assert sw.count('ui132')==1;w.write_text(sw.replace('ui132','ui133'));print(sha(i),sha(w))
