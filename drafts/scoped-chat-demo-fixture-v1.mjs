// In-memory fictional demo only, no fetch/storage/network. Role switching is
// deliberately not authentication. All content vanishes on reload.
const by=id=>document.getElementById(id);
const id=n=>'00000000-0000-4000-8000-'+String(n).padStart(12,'0');
const team=id(1),campus1=id(11),campus2=id(12);
const people=[
 {id:id(21),role:'coach',label:'架空コーチ'},
 {id:id(22),role:'athlete',label:'架空選手A',campus:campus1},
 {id:id(23),role:'athlete',label:'架空選手B',campus:campus2},
 {id:id(24),role:'parent',label:'架空選手Aの保護者',campus:campus1},
 {id:id(25),role:'parent',label:'架空選手Bの保護者',campus:campus2},
];
let current=people[0],rows=[],receipt=new Map(),dispose=null,clock=0,session=0;
const campuses=[{id:campus1,label:'架空の東拠点'},{id:campus2,label:'架空の西拠点'}];
const lookup=x=>people.find(p=>p.id===x);
const selectRecipients=(scope,subject,author=current.id)=>people.filter(p=>p.id!==author&&(scope==='broadcast'||(scope.startsWith(p.role+'_')&&(
 scope.endsWith('_all')||(scope.endsWith('_direct')&&p.id===subject)||(scope.endsWith('_campus')&&p.campus===subject)))));
const stamp=async set=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(set.map(p=>p.id).sort().join(',')))),b=>b.toString(16).padStart(2,'0')).join('');
const fail=code=>Object.assign(Error('架空の通信結果'),{code});
function add({p_id,p_scope,p_subject,p_body,p_discussion=false,p_to},audience,author=current,kind=p_scope){
 const target=lookup(p_subject)?.label??campuses.find(x=>x.id===p_subject)?.label;
 const row={id:p_id,scope:kind,author_role:author.role,author_id:author.id,body:p_body,target_label:target,reply_to:p_to??null,created_at:new Date(Date.now()+(clock++)*1000).toISOString(),discussion:p_discussion===true,audience:audience.map(p=>p.id)};
 rows.push(row);receipt.set(p_id,author.id);return row;
}
function reset(){
 rows=[];receipt=new Map();clock=0;
 const coach=people[0];
 for(const [scope,body,discussion] of [['broadcast','架空の連絡：今週の練習予定を確認してください。',false],['athlete_all','架空の選手向け：練習の感想を共有しましょう。',true],['parent_all','架空の保護者向け：集合時間のご案内です。',true]])
  add({p_id:crypto.randomUUID(),p_scope:scope,p_subject:null,p_body:body,p_discussion:discussion},selectRecipients(scope,null,coach.id),coach);
}
const includes=(row,who=current.id)=>row.author_id===who||row.audience.includes(who);
function groupRecipients(thread,actor=current){
 if(!thread?.discussion||!includes(thread,actor.id))throw fail('42501');
 return people.filter(p=>p.id!==actor.id&&(p.id===thread.author_id||thread.audience.includes(p.id)));
}
async function request(path,options){
 const actor=current,requestSession=session;
 if(!/^\/rest\/v1\/rpc\/[a-z_0-9]+$/.test(path)||options?.method!=='POST')throw fail('42501');
 const p=JSON.parse(options.body);if(p.p_team!==team)throw fail('42501');
 const name=path.split('/').at(-1),thread=rows.find(r=>r.id===p.p_to);
 if(name==='list_chat_dispatch_v1'){
  let page=rows.filter(r=>includes(r)).sort((a,b)=>b.created_at.localeCompare(a.created_at)||b.id.localeCompare(a.id));
  if(p.p_cursor){const start=page.findIndex(r=>r.id===p.p_cursor);page=start>=0?page.slice(start+1):[];}
  return page.slice(0,31).map(r=>({id:r.id,scope:r.scope,body:r.withdrawn?'コーチが投稿を取り下げました。':r.body,author_role:r.author_role,mine:r.author_id===actor.id,reply_to:r.reply_to,created_at:r.created_at,
   author_label:actor.role==='coach'?lookup(r.author_id)?.label:null,target_label:r.author_id===actor.id?r.target_label:null,
   can_reply:actor.role!=='coach'&&r.author_role==='coach'&&!r.reply_to,can_group_reply:r.discussion,can_withdraw:actor.role==='coach'&&r.scope==='group_reply'&&!r.withdrawn}));
 }
 if(name==='get_chat_dispatch_receipt_v1')return receipt.get(p.p_id)===actor.id;
 if(name==='list_chat_targets_v1'){
  if(actor.role!=='coach')throw fail('42501');
  return p.p_scope.endsWith('_campus')?campuses:people.filter(a=>p.p_scope===a.role+'_direct').map(a=>({id:a.id,label:a.label}));
 }
 if(name==='preview_chat_dispatch_v1'){
  if(actor.role!=='coach')throw fail('42501');
  const list=selectRecipients(p.p_scope,p.p_subject);return {count:list.length,stamp:await stamp(list)};
 }
 if(name==='preview_chat_group_v1'){
  const list=groupRecipients(thread,actor);return {count:list.length,stamp:await stamp(list)};
 }
 if(name==='withdraw_chat_group_reply_v1'){
  const row=rows.find(r=>r.id===p.p_id);if(actor.role!=='coach'||row?.scope!=='group_reply')throw fail('42501');
  row.withdrawn=true;return true;
 }
 if(!['send_chat_dispatch_v1','reply_chat_dispatch_v1','reply_chat_group_v1'].includes(name))throw fail('42501');
 if(receipt.has(p.p_id))return receipt.get(p.p_id)===actor.id;
 let list,kind;
 if(name==='send_chat_dispatch_v1'){
  if(actor.role!=='coach')throw fail('42501');
  list=selectRecipients(p.p_scope,p.p_subject);kind=p.p_scope;
 }else if(name==='reply_chat_dispatch_v1'){
  if(actor.role==='coach'||!thread||thread.author_role!=='coach'||!includes(thread,actor.id)||thread.reply_to)throw fail('42501');
  list=[lookup(thread.author_id)];kind='coach_reply';
 }else{list=groupRecipients(thread,actor);kind='group_reply';}
 if(kind!=='coach_reply'&&p.p_stamp!==await stamp(list))throw fail('40001');
 if(requestSession!==session||!list.length)throw fail('42501');
 add(p,list,actor,kind);
 if(by('lose').checked){by('lose').checked=false;throw fail('503');}
 return true;
}
function mount(){
 dispose?.();session++;current=people.find(p=>p.role===by('role').value);
 dispose=mountScopedChatRehearsal(by('demo'),{request,getSession:()=>String(session),getMemberships:()=>[{role:current.role,teams:{id:team,name:'架空チーム'}}],pending:new Map(),
  intro:'送信先・返信・送信結果の確認を試せます。実際の連絡先やデータには接続していません。'});
}
by('role').onchange=mount;by('reset').onclick=()=>{reset();by('role').value='coach';by('lose').checked=false;mount();};
reset();mount();
