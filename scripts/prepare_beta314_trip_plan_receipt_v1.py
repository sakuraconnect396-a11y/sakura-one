"""Keep trip-plan saves scoped, and require readback before retrying an uncertain write."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='0cc9f3dd4e2f5f8be02039bfed63a80937ea46bcc154c55468226824d51c9153'
s=p.read_text()
a=s.index('function tripCard049(');b=s.index('\nfunction calendarAttendPill256',a)
s=s[:a]+"""const tripPending314=new Map();
function tripCard049(team,event,coach,current){
 const card=document.createElement('details');
 card.append(scheduleElement037('summary','遠征・合宿の案内'));
 const body=document.createElement('div');card.append(body);
 const session=token,owner=uid,auth314=authRevision,key314=JSON.stringify([team,event.id]);
 const alive=()=>current()&&card.isConnected&&session===token&&owner===uid&&auth314===authRevision;
 const filter=new URLSearchParams({team_id:'eq.'+team,event_id:'eq.'+event.id});
 const endpoint='/rest/v1/trip_plans_049?'+filter;
 const fields=[['meeting_time','集合時刻（初日）','time',null],['meeting_place','集合場所','text',160],
    ['transport','移動の案内','textarea',500],['lodging','宿泊の案内','textarea',300],['packing','持ち物','textarea',800]];
 const pending=()=>{const x=tripPending314.get(key314);return coach&&x?.session===session&&x.owner===owner&&x.auth===auth314?x:null;};
 const validRow=row=>!!row&&row.team_id===team&&row.event_id===event.id&&typeof row.published==='boolean'&&
  (row.meeting_time===null||typeof row.meeting_time==='string'&&/^(?:[01]\\d|2[0-3]):[0-5]\\d(?::[0-5]\\d(?:\\.\\d+)?)?$/.test(row.meeting_time))&&
  fields.filter(([name])=>name!=='meeting_time').every(([name])=>typeof row[name]==='string');
 const timeNorm=v=>v==null||v===''?null:v.length===5?v+':00':v.replace(/\\.0+$/,'');
 const matches=(row,payload)=>validRow(row)&&row.published===payload.published&&
  fields.every(([name])=>name==='meeting_time'?timeNorm(row[name])===timeNorm(payload[name]):row[name]===payload[name]);
 async function read(){
  const rows=await request(endpoint);
  if(!Array.isArray(rows)||rows.length>1||rows.length&&!validRow(rows[0]))throw Error('案内の範囲が一致しません。');
  return rows[0]||null;
 }
 let generation=0;
 function error(active,text='案内を取得できませんでした。'){
  if(!active())return;body.replaceChildren(scheduleElement037('p',text),scheduleButton037('案内を再取得',load));
 }
 function renderPlan(plan,active,notice='',restore=null){
  if(!active())return;body.replaceChildren();
  if(!coach){
   if(!plan||!plan.published)body.append(scheduleElement037('p','閲覧できる案内はありません。'));
   else for(const [label,value] of [['集合時刻',plan.meeting_time?.slice(0,5)],['集合場所',plan.meeting_place],['移動',plan.transport],['宿泊',plan.lodging],['持ち物',plan.packing]]){
    if(value)body.append(scheduleElement037('p',label+'：'+value));
   }
   return;
  }
  const form=document.createElement('form');form.className='schedule-editor037';
  const status=scheduleElement037('p',notice);status.setAttribute('role','status');
  for(const [name,label,type,max] of fields){
   const field=developmentField038([name,label,type,false,null,max]);
   field.querySelector('[name]').value=name==='meeting_time'?(plan?.[name]?.slice(0,5)||''):(plan?.[name]||'');form.append(field);
  }
  const shared=scheduleElement037('label','出欠登録済みの選手・保護者に公開');
  const published=document.createElement('input');published.type='checkbox';published.checked=plan?.published===true;shared.prepend(published);
  const save=scheduleElement037('button','遠征・合宿の案内を保存');save.className='primary';
  if(restore){
   const btn=scheduleButton037('送信前の入力に戻す',()=>{
    if(!active()||pending())return;
    for(const [name] of fields)form.querySelector('[name='+name+']').value=name==='meeting_time'?(restore[name]?.slice(0,5)||''):(restore[name]||'');
    published.checked=restore.published;btn.remove();status.textContent='送信前の入力に戻しました。内容を確認して保存してください。';
   });form.append(btn);
  }
  form.append(shared,save,status);body.append(form);
  form.onsubmit=async ev=>{
   ev.preventDefault();if(!active()||save.disabled)return;
   if(pending()){load();return;}
   const input=new FormData(form);
   const payload=Object.fromEntries(fields.map(([name])=>[name,String(input.get(name)).trim()]));
   payload.meeting_time=payload.meeting_time||null;payload.published=published.checked;
   if(payload.published&&!payload.meeting_place){status.textContent='公開する前に集合場所を入力してください。';return;}
   const tx={session,owner,auth:auth314,payload,busy:true,paint:null};
   tripPending314.set(key314,tx);paintPending(tx,active);
   let result=null,denied=false;
   try{
    const rows=await request(plan?endpoint:'/rest/v1/trip_plans_049',{method:plan?'PATCH':'POST',prefer:'return=representation',
     body:JSON.stringify(plan?payload:{...payload,team_id:team,event_id:event.id})});
    if(Array.isArray(rows)&&rows.length===1&&matches(rows[0],payload))result=rows[0];
   }catch(e){denied=!!e?.isAccessError;}
   finally{
    if(tripPending314.get(key314)!==tx)return;
    tx.busy=false;
    if(result||denied)tripPending314.delete(key314);
    tx.paint?.(result,denied);
   }
  };
 }
 function paintPending(tx,active){
  if(!active()||pending()!==tx)return;
  body.replaceChildren();
  const status=scheduleElement037('p',tx.busy?'案内を保存しています…':'保存結果を確認できませんでした。再送する前に最新の案内を確認してください。');
  status.setAttribute('role','status');body.append(status);
  const preview=scheduleElement037('div');preview.append(scheduleElement037('strong','送信前の内容'));
  for(const [name,label] of fields)if(tx.payload[name])preview.append(scheduleElement037('p',label+'：'+tx.payload[name]));
  preview.append(scheduleElement037('p',tx.payload.published?'公開する':'下書き'));body.append(preview);
  tx.paint=(result,denied)=>{
   if(!active())return;
   if(denied){error(active,'案内を保存できませんでした。所属・権限を確認してください。');return;}
   if(result){renderPlan(result,active,result.published?'案内を公開しました。':'案内を下書き保存しました。');return;}
   paintPending(tx,active);
  };
  if(tx.busy)return;
  const check=scheduleButton037('最新の案内を確認',async()=>{
   if(!active()||pending()!==tx||tx.busy||check.disabled)return;
   check.disabled=true;status.textContent='最新の案内を確認しています…';
   try{
    const plan=await read();if(!active()||pending()!==tx)return;
    tripPending314.delete(key314);
    const matched=matches(plan,tx.payload);
    renderPlan(plan,active,matched?'案内の保存内容を確認しました。':'送信前の内容と一致しません。最新の案内を確認してから編集してください。',matched?null:tx.payload);
   }catch(e){
    if(!active()||pending()!==tx)return;
    if(e?.isAccessError){tripPending314.delete(key314);error(active,'案内を確認できません。所属・権限を確認してください。');return;}
    status.textContent='最新の案内を取得できませんでした。再送せず、もう一度確認してください。';
   }finally{check.disabled=false;}
  });
  body.append(check);
 }
 async function load(){
  const revision=++generation;body.replaceChildren();
  const active=()=>alive()&&card.open&&revision===generation;
  if(!active())return;
  const tx=pending();if(tx){paintPending(tx,active);return;}
  body.textContent='案内を読み込んでいます…';
  try{
   const plan=await read();if(!active())return;
   const inFlight=pending();if(inFlight){paintPending(inFlight,active);return;}
   renderPlan(plan,active);
  }catch{error(active);}
 }
 card.ontoggle=load;
 return card;
}""" + s[b:]
assert s.count('function reset(){directSchedulePending311.clear()')==1
s=s.replace('function reset(){directSchedulePending311.clear()','function reset(){tripPending314.clear();directSchedulePending311.clear()')
assert s.count('更新313')==1;s=s.replace('更新313','更新314')
p.write_text(s)
