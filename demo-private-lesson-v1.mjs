import {mountPrivateLessonV1} from './private-lesson-booking-v1.mjs';
import {holidayNames} from './demo-lesson-holidays-v1.mjs';

// Demo only: no API credentials, fetch, external messages, or persistent storage.
const $=id=>document.getElementById(id);
const athletes=[{id:'demo-a',name:'架空選手 A',status:'active'},{id:'demo-b',name:'架空選手 B',status:'active'}];
const team='demo-team';
const dateJST=d=>new Date(+new Date(d)+9*3600000).toISOString().slice(0,10);
const plus=(date,n)=>{const d=new Date(date+'T00:00:00Z');d.setUTCDate(d.getUTCDate()+n);return d.toISOString().slice(0,10)};
const today=dateJST(Date.now());const first=plus(today,3),second=plus(today,4);
let role='coach',child='demo-a',day=first,month=day.slice(0,7),generation=0,ctl=null,store=new Map();
const clone=r=>structuredClone(r);
function initial(){
 store=new Map([['demo-seed',{id:'demo-seed',team_id:team,athlete_id:'demo-a',athlete_name:'架空選手 A',options:[{start:first+'T18:00:00+09:00',end:first+'T19:00:00+09:00'},{start:second+'T17:30:00+09:00',end:second+'T18:30:00+09:00'}],location:'架空競技場',detail:'フォーム確認・個人練習（架空例）',state:'open',choice:null,starts_at:null,ends_at:null,revision:1}]]);
}
initial();
function canSee(r,who,selected){return who==='coach'||r.athlete_id===selected}
function answerRow(r,who){return {...clone(r),role:who}}
function fail(message,code='22023'){const e=new Error(message);e.code=code;return e}
function validOptions(options){
 if(!Array.isArray(options)||!options.length||options.length>8)throw fail('候補日時を確認してください');
 const result=options.map(o=>{
  const s=Date.parse(o.start),e=Date.parse(o.end);
  if(!Number.isFinite(s)||!Number.isFinite(e)||s<Date.now()||e<=s||e-s>12*3600000||dateJST(s)!==dateJST(e))throw fail('日時を確認してください');
  return {start:o.start,end:o.end};
 });
 if(new Set(result.map(o=>o.start+'|'+o.end)).size!==result.length)throw fail('候補が重複しています');
 return result;
}
function confirmSlot(r,index){
 const option=r.options[index-1];if(!option||Date.parse(option.start)<Date.now())throw fail('日時を確認してください');
 for(const other of store.values())if(other.id!==r.id&&other.state==='confirmed'&&Date.parse(other.starts_at)<Date.parse(option.end)&&Date.parse(other.ends_at)>Date.parse(option.start))throw fail('重複日時があります','23P01');
 return {...r,choice:index,state:'confirmed',starts_at:option.start,ends_at:option.end};
}
async function mockCall(rpc,p,who,selected,gen){
 if(gen!==generation||p.p_team!==team)throw fail('操作できません','42501');
 if(rpc==='lesson_bookings_read_v1'){
  return [...store.values()].filter(r=>canSee(r,who,selected)&&(!p.p_athlete||r.athlete_id===p.p_athlete)&&r.options.some(o=>Date.parse(o.start)<Date.parse(p.p_to)&&Date.parse(o.end)>Date.parse(p.p_from))).map(r=>answerRow(r,who));
 }
 let r=store.get(p.p_id);
 if(rpc==='lesson_booking_read_one_v1')return r&&canSee(r,who,selected)?answerRow(r,who):null;
 if(rpc!=='lesson_booking_write_v1')throw fail('未接続');
 const action=p.p_action;
 if(['create','create_confirmed'].includes(action)){
  if(who!=='coach'||!athletes.some(a=>a.id===p.p_athlete))throw fail('操作できません','42501');
  const options=validOptions(p.p_options);
  if(r){if(r.athlete_id===p.p_athlete&&JSON.stringify(r.options)===JSON.stringify(options)&&r.location===(p.p_location||'')&&r.detail===(p.p_detail||''))return answerRow(r,who);throw fail('変更されています','40001')}
  r={id:p.p_id,team_id:team,athlete_id:p.p_athlete,athlete_name:athletes.find(a=>a.id===p.p_athlete).name,options,location:p.p_location||'',detail:p.p_detail||'',state:'open',choice:null,starts_at:null,ends_at:null,revision:1};
  if(action==='create_confirmed'){if(options.length!==1)throw fail('確定日時は1件');r=confirmSlot(r,1)}
 }else{
  if(!r||!canSee(r,who,selected)||(action==='request'?who==='coach':who!=='coach'))throw fail('操作できません','42501');
  if(r.revision!==p.p_revision||r.state==='cancelled')throw fail('変更されています','40001');
  r=clone(r);r.revision++;
  if(action==='request'){
   const o=r.options[p.p_choice-1];if(!['open','requested'].includes(r.state)||!o||Date.parse(o.start)<Date.now())throw fail('候補を確認');
   r.state='requested';r.choice=p.p_choice;
  }else if(action==='confirm'){
   if(r.state!=='requested'||r.choice!==p.p_choice)throw fail('希望日時を確認','40001');
   r=confirmSlot(r,p.p_choice);
  }else if(action==='offer'||action==='replace_confirmed'){
   r.options=validOptions(p.p_options);r.location=p.p_location||'';r.detail=p.p_detail||'';r.choice=null;r.starts_at=null;r.ends_at=null;r.state='open';
   if(action==='replace_confirmed'){if(r.options.length!==1)throw fail('確定日時は1件');r=confirmSlot(r,1)}
  }else if(action==='cancel'){r.state='cancelled';r.starts_at=null;r.ends_at=null}
  else throw fail('操作できません');
 }
 store.set(r.id,r);drawGrid();return answerRow(r,who);
}
function drawGrid(){
 const grid=$('calendar');grid.replaceChildren();$('month-label').textContent=month.slice(0,4)+'年'+Number(month.slice(5))+'月';
 ['日','月','火','水','木','金','土'].forEach(x=>{const span=document.createElement('span');span.textContent=x;grid.append(span)});
 const start=new Date(month+'-01T00:00:00Z');for(let i=0;i<start.getUTCDay();i++)grid.append(document.createElement('span'));
 for(let key=month+'-01';key.startsWith(month);key=plus(key,1)){
  const n=new Date(key+'T00:00:00Z').getUTCDay(),b=document.createElement('button');b.type='button';b.dataset.logDate=key;b.textContent=Number(key.slice(-2));b.setAttribute('aria-pressed',String(key===day));b.setAttribute('aria-label',key+(holidayNames.get(key)?' '+holidayNames.get(key):''));b.dataset.sat=String(n===6);b.dataset.sun=String(n===0);
  if(key===today)b.setAttribute('aria-current','date');
  if(holidayNames.has(key)){b.dataset.holiday='true';const label=document.createElement('small');label.textContent=holidayNames.get(key);b.append(label)}
  const rs=[...store.values()].filter(r=>canSee(r,role,child)&&r.state==='confirmed'&&dateJST(r.starts_at)===key);
  if(rs.length===1){const time=document.createElement('small');time.className='confirmed';time.textContent=new Date(Date.parse(rs[0].starts_at)+9*3600000).toISOString().slice(11,16);b.append(time)}
  b.addEventListener('click',()=>{day=key;render();$('selection').scrollIntoView({block:'start',behavior:'smooth'})});grid.append(b);
 }
}
function render(){
 drawGrid();$('selected-heading').textContent=day+' の予定';
 const name=holidayNames.get(day);$('holiday-name').hidden=!name;$('holiday-name').textContent=name?'祝日・休日：'+name:'';
 ctl?.update({month,day,athlete:role==='coach'?'':child,annual:false,visible:true});
}
function mount(){
 generation++;const gen=generation,who=role,selected=child;
 $('person-label').hidden=role==='coach';
 for(const b of $('roles').querySelectorAll('button'))b.setAttribute('aria-pressed',String(b.dataset.role===role));
 $('role-guide').textContent=role==='coach'?'日付をタップし、選手と候補日時を選んで登録します。':role==='athlete'?'自分の候補日時を選び、コーチの確定を待ちます。':'表示中のお子さんの希望日時を選び、コーチの確定を待ちます。';
 const root=document.createElement('section');$('lesson-mount').replaceChildren(root);
 ctl=mountPrivateLessonV1(root,{team,coach:role==='coach',athletes:role==='coach'?athletes:athletes.filter(a=>a.id===child),call:(rpc,p)=>mockCall(rpc,p,who,selected,gen),current:()=>generation===gen,calendar:()=>$('calendar')});
 render();
}
function move(n){const d=new Date(month+'-01T00:00:00Z');d.setUTCMonth(d.getUTCMonth()+n);month=d.toISOString().slice(0,7);day=month+'-01';render()}
$('prev').onclick=()=>move(-1);$('next').onclick=()=>move(1);$('today').onclick=()=>{day=today;month=day.slice(0,7);render()};
for(const b of $('roles').querySelectorAll('button'))b.onclick=()=>{role=b.dataset.role;mount()};
$('person').onchange=e=>{child=e.target.value;mount()};
$('reset').onclick=()=>{if(confirm('確認用の操作内容を初期状態に戻しますか？')){initial();role='coach';child='demo-a';$('person').value=child;day=first;month=day.slice(0,7);mount()}};
mount();
