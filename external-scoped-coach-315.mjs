// Isolated scoped-coach review. All data and authorization come from narrow RPCs.
const uuid=v=>typeof v==='string'&&/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i.test(v);
const day=v=>typeof v==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(v);
const text=v=>typeof v==='string';
const unique=(rows,key)=>new Set(rows.map(key)).size===rows.length;
const authDenied=e=>e?.isAccessError===true||['42501','PGRST301','PGRST303'].includes(e?.code);
export function scopedCoachApi315({request}){
 const rpc=(name,data={})=>request('/rest/v1/rpc/'+name,{method:'POST',body:JSON.stringify(data)});
 return {
  teams:async()=>{const rows=await rpc('external_my_location_teams_315');
   if(!Array.isArray(rows)||!unique(rows,r=>r.team_id)||rows.some(r=>!uuid(r.team_id)||!text(r.team_name)||!Array.isArray(r.locations)||!unique(r.locations,l=>l.id)||r.locations.some(l=>!uuid(l.id)||!text(l.name))))throw Error('Invalid scoped teams');
   return rows;},
  roster:team=>rpc('external_location_roster_315',{p_team:team}),
  events:(team,first,last)=>rpc('external_location_events_315',{p_team:team,p_first:first,p_last:last}),
  menus:(team,first,last)=>rpc('external_location_menus_315',{p_team:team,p_first:first,p_last:last}),
  responses:(team,event)=>rpc('external_location_responses_315',{p_team:team,p_event:event})
 };
}
export function mountScopedCoach315(root,{api,active,allowReturn=false,onClose=()=>{},initial=[],today=new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Tokyo',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date())}){
 const doc=root.ownerDocument;
 const el=(p,tag,content)=>{const n=doc.createElement(tag);if(content!==undefined)n.textContent=content;p.append(n);return n;};
 const btn=(p,name,fn)=>{const b=el(p,'button',name);b.type='button';b.className='soft';b.onclick=fn;return b;};
 let generation=0,team=initial[0]?.team_id,tab='events',month=today.slice(0,7),disposed=false;
 const alive=n=>!disposed&&active()&&n===generation;
 function windowFor(){const [y,m]=month.split('-').map(Number);return [month+'-01',month+'-'+String(new Date(Date.UTC(y,m,0)).getUTCDate()).padStart(2,'0')];}
 const moveMonth=n=>{const [y,m]=month.split('-').map(Number),d=new Date(Date.UTC(y,m-1+n,1));month=d.toISOString().slice(0,7);void load();};
 function shell(){
  root.replaceChildren();el(root,'h2','担当コーチ');
  el(root,'p','担当拠点の選手・予定を確認できます。月謝や全体管理は管理者が行います。');
  if(allowReturn)btn(root,'通常画面に戻る',()=>{dispose();onClose();});
  return root;
 }
 function fail(message){shell();el(root,'p',message).setAttribute('role','status');btn(root,'担当情報を再確認',()=>load());}
 async function load(){
  if(disposed||!active())return;
  const n=++generation;shell();el(root,'p','担当情報を確認しています…').setAttribute('role','status');
  try{
   const teams=await api.teams();if(!alive(n))return;
   if(!teams.length){fail('現在利用できる担当コーチの所属がありません。管理者にご確認ください。');return;}
   if(!teams.some(r=>r.team_id===team))team=teams[0].team_id;
   const t=teams.find(r=>r.team_id===team);const siteSet=new Set(t.locations.map(l=>l.id));const scope=[team,[...siteSet].sort().join(',')].join(':');
   shell();
   const label=el(root,'label','チーム'),select=el(label,'select');select.setAttribute('aria-label','担当チーム');
   for(const row of teams){const option=el(select,'option',row.team_name);option.value=row.team_id;}select.value=team;
   select.onchange=()=>{team=select.value;void load();};
   el(root,'p','担当拠点：'+(t.locations.map(l=>l.name).join('、')||'利用中の拠点なし'));
   btn(root,'担当情報を更新',()=>load());
   const nav=el(root,'div');nav.className='scoped-tabs315';
   for(const [key,name] of [['events','予定'],['roster','選手'],['menus','練習メニュー']]){
    const b=btn(nav,name,()=>{tab=key;void load();});b.setAttribute('aria-pressed',String(tab===key));b.className=tab===key?'primary':'soft';
   }
   if(!siteSet.size){el(root,'p','担当拠点の設定を管理者にご確認ください。');return;}
   const [first,last]=windowFor();
   if(tab!=='roster'){
    const dates=el(root,'div');dates.className='scoped-month315';
    btn(dates,'前月',()=>moveMonth(-1));el(dates,'strong',month.replace('-','年')+'月');btn(dates,'翌月',()=>moveMonth(1));
   }
   const body=el(root,'div');body.dataset.scopeBody315='';el(body,'p','取得中…').setAttribute('role','status');
   const rows=await (tab==='roster'?api.roster(team):tab==='events'?api.events(team,first,last):api.menus(team,first,last));
   if(!alive(n))return;
   if(!Array.isArray(rows))throw Error('Invalid rows');
   // Check current assignment after obtaining private data before display.
   const current=await api.teams();if(!alive(n))return;
   const latest=current.find(r=>r.team_id===team);
   if(!latest||[team,latest.locations.map(l=>l.id).sort().join(',')].join(':')!==scope){fail('担当拠点が変更されました。再確認してください。');return;}
   body.replaceChildren();
   if(tab==='roster'){
    if(rows.some(r=>!uuid(r.athlete_id)||!text(r.athlete_name)||!siteSet.has(r.location_id)||!text(r.location_name)||!text(r.status))||!unique(rows,r=>r.athlete_id+':'+r.location_id))throw Error('Outside scope');
    const people=new Map();
    for(const r of rows){const p=people.get(r.athlete_id)||{...r,sites:[]};p.sites.push(r.location_name);people.set(r.athlete_id,p);}
    el(body,'h3','担当選手 '+people.size+'名');for(const p of people.values()){
     const card=el(body,'article');card.className='item';el(card,'strong',p.athlete_name);el(card,'p',[p.grade,p.event,({active:'在籍',paused:'休会',graduated:'卒業',withdrawn:'退会'}[p.status]||'状態未確認')].filter(Boolean).join(' ／ '));el(card,'p',p.sites.join('、'));
    }
   }else if(tab==='events'){
    if(rows.some(r=>!day(r.event_date)||!text(r.title)||typeof r.cancelled!=='boolean'||typeof r.calendar_closure!=='boolean'||(!siteSet.has(r.location_id)&&!(r.event_id===null&&r.location_id===null&&r.title==='チーム休み'&&r.calendar_closure===true&&r.notes===null)))||!unique(rows.filter(r=>r.event_id),r=>r.event_id))throw Error('Outside scope');
    if(!rows.length)el(body,'p','この月の予定はありません。');
    for(const r of rows){
     const card=el(body,'article');card.className='item';el(card,'strong',r.event_date+(r.end_date&&r.end_date!==r.event_date?'〜'+r.end_date:'')+' '+r.title+(r.cancelled?'（中止）':''));
     if(r.location_name)el(card,'p',[r.start_time?.slice(0,5),r.end_time?.slice(0,5),r.location_name].filter(Boolean).join(' ／ '));
     if(r.notes)el(card,'p',r.notes);
     if(uuid(r.event_id)&&r.attendance_required&&!r.cancelled&&!r.calendar_closure){
      const details=el(card,'details');el(details,'summary','登録済みの出欠を確認');const sub=el(details,'div');
      let v=0;
      details.ontoggle=async()=>{
       const k=++v;sub.replaceChildren();if(!details.open||!alive(n))return;
       const check=()=>alive(n)&&k===v&&details.open;
       el(sub,'p','確認中…').setAttribute('role','status');
       try{
        const data=await api.responses(team,r.event_id);if(!check())return;
        const after=await api.teams();if(!check())return;
        if(!after.some(t=>t.team_id===team&&t.locations.map(l=>l.id).sort().join(',')===[...siteSet].sort().join(','))){fail('担当拠点が変更されました。再確認してください。');return;}
        if(!Array.isArray(data)||!unique(data,a=>a.athlete_id)||data.some(a=>!uuid(a.athlete_id)||!text(a.athlete_name)||!['attending','absent','undecided'].includes(a.response_status)||typeof a.related_event_restricted!=='boolean'||(a.related_event_restricted&&(a.reason!==null||a.related_event_id!==null))))throw Error();
        sub.replaceChildren();el(sub,'p','登録済みの回答だけを表示します。参加予定総数・実際の出席記録ではありません。');
        for(const a of data){const line=el(sub,'p',a.athlete_name+'：'+({attending:'参加予定',absent:'欠席',undecided:'回答未確定'}[a.response_status]));if(a.reason)el(line,'small',' '+a.reason);if(a.related_event_restricted)el(line,'small','（他拠点の関連情報は非表示）');}
        if(!data.length)el(sub,'p','登録済みの回答はありません。');
       }catch(e){if(!check())return;if(authDenied(e))fail('利用権限を確認できません。再確認してください。');else{sub.replaceChildren();el(sub,'p','出欠を取得できませんでした。いったん閉じて開き直してください。');}}
      };
     }
    }
   }else{
    if(rows.some(r=>!uuid(r.menu_id)||!day(r.training_date)||!text(r.detail)||r.draft===true)||!unique(rows,r=>r.menu_id))throw Error('Invalid menu');
    if(!rows.length)el(body,'p','この月の担当練習メニューはありません。');
    for(const r of rows){const card=el(body,'article');card.className='item';el(card,'strong',r.training_date);el(card,'p',r.detail);if(r.notes)el(card,'p',r.notes);}
   }
  }catch(e){if(alive(n))fail(authDenied(e)?'利用権限を確認できません。管理者にご確認ください。':'担当情報を取得できませんでした。再確認してください。');}
 }
 function dispose(){disposed=true;generation++;root.replaceChildren();}
 void load();
 return {dispose,refresh:()=>load()};
}
