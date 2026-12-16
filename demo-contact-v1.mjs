import {createAttendanceDemo} from './demo-attendance-v1.mjs';
import {mountScopedChatRehearsal,scopesV1} from './chat-scoped-rehearsal-v1.mjs';

// Demo fixture only. Never pass the app's authenticated transport to this file.
const id=n=>'d3000000-0000-4000-8000-'+String(n).padStart(12,'0');
const team=id(1), east=id(2), west=id(3);
const roster=[
 {id:id(11),role:'athlete',label:'選手A',campus:east},
 {id:id(12),role:'athlete',label:'選手B',campus:west},
 {id:id(21),role:'parent',label:'選手Aの保護者',campus:east},
 {id:id(22),role:'parent',label:'選手Bの保護者',campus:west},
];
const currentPerson={coach:{id:id(10),label:'コーチ'},athlete:roster[0],parent:roster[2]};
const campusNames={[east]:'東拠点',[west]:'西拠点'};
const groups=new Set(['athlete_all','athlete_campus','parent_all','parent_campus']);
const labels={coach:'送信先を選び、宛先を確認してから送信を試せます。',athlete:'選手A（東拠点）に届く連絡だけを表示します。',parent:'選手Aの保護者（東拠点）に届く連絡だけを表示します。'};
const status=document.querySelector('#demo-unavailable');
const enabled=location.protocol==='https:'&&/^[0-9a-f]{8}\.sakura-one\.pages\.dev$/.test(location.hostname)
 ||location.protocol==='http:'&&location.hostname==='127.0.0.1'&&Boolean(location.port);
if(enabled){
 const container=document.querySelector('#demo-contact'), panel=document.querySelector('#demo-scoped');
 const buttons=[...document.querySelectorAll('#demo-role button')],help=document.querySelector('#demo-role-help');
 const attendance=createAttendanceDemo(document.querySelector('#demo-attendance-panel'));
 let role='coach',session={},rows=new Map(),dispose=()=>{},clock=0;

 function seed(){
  rows=new Map();clock=0;
  pin(id(30),'broadcast','次の練習は土曜の16時からです。',roster.map(r=>r.id));
  pin(id(31),'athlete_all','次の練習の目標を、このグループに返信してみよう。',roster.filter(r=>r.role==='athlete').map(r=>r.id),{discussion:true});
  pin(id(32),'parent_all','来月の練習予定について、質問はコーチに個別返信してください。',roster.filter(r=>r.role==='parent').map(r=>r.id));
 }
 function pin(messageId,scope,body,audience,extra={}){
  if(rows.has(messageId))return true;
  if(rows.size>=100||typeof body!=='string'||!body.trim()||[...body].length>2000)return false;
  rows.set(messageId,{id:messageId,scope,body,author_role:role,author_label:currentPerson[role].label,
   author:currentPerson[role].id,created_at:new Date(Date.UTC(2026,11,16,7,30,clock++)).toISOString(),audience,...extra});
  return true;
 }
 function targets(scope){
  return scope.endsWith('_campus')?Object.entries(campusNames).map(([id,label])=>({id,label})):
   scope.endsWith('_direct')?roster.filter(r=>scope.startsWith(r.role)).map(({id,label})=>({id,label})):[];
 }
 function recipients(scope,subject){
  return roster.filter(r=>scope==='broadcast'||(scope.startsWith(r.role)&&
   (scope.endsWith('_all')||scope.endsWith('_direct')&&r.id===subject||scope.endsWith('_campus')&&r.campus===subject))).map(r=>r.id);
 }
 const audienceInfo=(members)=>({count:members.length,stamp:members.map(x=>x.slice(-2)).join('').padEnd(64,'0')});
 function visible(row,userId){return row.author===userId||row.audience.includes(userId);}
 const selectedLabel=(scope,subject)=>targets(scope).find(x=>x.id===subject)?.label;
 const unavailable=()=>Object.assign(new Error('Demo action unavailable'),{code:'42501'});
 async function request(path,opts){
  const prefix='/rest/v1/rpc/',p=JSON.parse(opts.body);
  if(!path.startsWith(prefix)||opts.method!=='POST'||p.p_team!==team)throw unavailable();
  const action=path.slice(prefix.length),person=currentPerson[role];
  if(action==='list_chat_dispatch_v1'){
   return [...rows.values()].reverse().filter(row=>visible(row,person.id)&&(!p.p_before||row.created_at<p.p_before)).slice(0,31)
    .map(({author,audience,discussion,...row})=>({...row,mine:author===person.id,
     can_reply:role!=='coach'&&row.author_role==='coach'&&!row.reply_to,
     can_group_reply:discussion===true&&!row.reply_to,
     can_withdraw:role==='coach'&&row.scope==='group_reply'&&!row.withdrawn}));
  }
  if(action==='withdraw_chat_group_reply_v1'){
   const row=rows.get(p.p_id);if(role!=='coach'||row?.scope!=='group_reply'||row.withdrawn)throw unavailable();
   rows.set(row.id,{...row,body:'コーチが投稿を取り下げました。',withdrawn:true});return true;
  }
  if(action==='list_chat_targets_v1'||action==='preview_chat_dispatch_v1'||action==='send_chat_dispatch_v1'){
   if(role!=='coach'||!Object.hasOwn(scopesV1,p.p_scope))throw unavailable();
   if(action==='list_chat_targets_v1')return p.p_after?[]:targets(p.p_scope);
   const audience=recipients(p.p_scope,p.p_subject),info=audienceInfo(audience);
   if(action==='preview_chat_dispatch_v1')return info;
   if(!info.count||info.stamp!==p.p_stamp)throw unavailable();
   return pin(p.p_id,p.p_scope,p.p_body,audience,{target_label:selectedLabel(p.p_scope,p.p_subject),
    discussion:p.p_discussion===true&&groups.has(p.p_scope)});
  }
  const source=rows.get(p.p_to);
  if(!source||source.reply_to||source.author_role!=='coach'||!visible(source,person.id))throw unavailable();
  if(action==='reply_chat_dispatch_v1'&&role!=='coach')return pin(p.p_id,'private_reply',p.p_body,[source.author],{reply_to:source.id});
  if((action==='preview_chat_group_v1'||action==='reply_chat_group_v1')&&source.discussion){
   const audience=[source.author,...source.audience].filter(x=>x!==person.id),info=audienceInfo(audience);
   if(action==='preview_chat_group_v1')return info;
   if(!info.count||info.stamp!==p.p_stamp)throw unavailable();
   return pin(p.p_id,'group_reply',p.p_body,audience,{reply_to:source.id});
  }
  throw unavailable();
 }
 function open(nextRole){
  dispose();role=nextRole;session={};
  buttons.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.role===role)));
  help.textContent=labels[role];
  attendance.render(role);
  dispose=mountScopedChatRehearsal(panel,{request,getSession:()=>session,
   getMemberships:()=>[{role,teams:{id:team,name:'架空のチーム'}}],
   intro:'送信先と、立場によって見える連絡の違いを試せます。'});
 }
 buttons.forEach(b=>b.onclick=()=>open(b.dataset.role));
 document.querySelector('#demo-reset').onclick=()=>{role='coach';seed();attendance.reset();document.querySelector('#demo-attendance').open=false;open('coach');};
 seed();container.hidden=false;status.hidden=true;open('coach');
}
