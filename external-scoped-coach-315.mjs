// Isolated scoped-coach review. All data and authorization come from narrow RPCs.
import {mountCoachInviteAcceptance315} from './external-coach-invite-315.mjs';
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
  join:(root,options)=>mountCoachInviteAcceptance315(root,{...options,request}),
  progress:(team,athlete)=>rpc('external_location_progress_315',{p_team:team,p_athlete:athlete}),
  guide:payload=>rpc('external_location_guide_315',payload),
  roster:team=>rpc('external_location_roster_315',{p_team:team}),
  events:(team,first,last)=>rpc('external_location_events_315',{p_team:team,p_first:first,p_last:last}),
  menus:(team,first,last)=>rpc('external_location_menus_315',{p_team:team,p_first:first,p_last:last}),
  responses:(team,event)=>rpc('external_location_responses_315',{p_team:team,p_event:event}),
  createPractice:payload=>rpc('external_location_create_practice_315',payload),
  setResponse:payload=>rpc('external_location_set_response_315',payload),
  publishMenu:payload=>rpc('external_location_publish_menu_315',payload),
  menuStatus:(team,menu)=>rpc('external_location_menu_status_315',{p_team:team,p_menu:menu}),
  practiceEditState:(team,event,request=null)=>rpc('external_location_practice_edit_state_315',{p_team:team,p_event:event,p_request:request}),
  updatePractice:payload=>rpc('external_location_update_practice_315',payload)
 };
}
export function mountScopedCoach315(root,{api,active,allowReturn=false,onClose=()=>{},initial=[],pending=new Map(),notice=new Map(),responsePending=new Map(),menuPending=new Map(),menuNotice=new Map(),editPending=new Map(),editNotice=new Map(),today=new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Tokyo',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date())}){
 const doc=root.ownerDocument;
 const el=(p,tag,content)=>{const n=doc.createElement(tag);if(content!==undefined)n.textContent=content;p.append(n);return n;};
 const btn=(p,name,fn)=>{const b=el(p,'button',name);b.type='button';b.className='soft';b.onclick=fn;return b;};
 let generation=0,team=initial[0]?.team_id,tab='events',month=today.slice(0,7),disposed=false;
 const alive=n=>!disposed&&active()&&n===generation;
 const rosterValid=(rows,sites)=>Array.isArray(rows)&&unique(rows,r=>r.athlete_id+':'+r.location_id)&&rows.every(r=>uuid(r.athlete_id)&&text(r.athlete_name)&&sites.has(r.location_id)&&text(r.location_name)&&text(r.status));
 const menuVerified=(rows,p)=>Array.isArray(rows)&&rows.length===1&&rows[0].menu_id===p.p_menu&&rows[0].location_id===p.p_location&&rows[0].training_date===p.p_date&&rows[0].detail===p.p_detail&&rows[0].notes===p.p_notes&&Array.isArray(rows[0].target_ids)&&rows[0].target_ids.every(uuid)&&unique(rows[0].target_ids,x=>x)&&[...rows[0].target_ids].sort().join(',')===p.p_athletes.join(',');
 const timestamp=v=>typeof v==='string'&&Number.isFinite(Date.parse(v));
 const comparable=(a,b)=>a.updated_at===b.p_expected_updated_at&&a.response_status===b.p_expected_status&&a.reason===b.p_expected_reason;
 const verified=(rows,p)=>rows.some(r=>r.event_id===p.p_event&&r.location_id===p.p_location&&r.event_date===p.p_date&&r.end_date===p.p_date&&r.event_type==='practice'&&r.title===p.p_title&&r.start_time?.slice(0,8)===p.p_start+':00'&&r.end_time?.slice(0,8)===p.p_end+':00'&&r.notes===p.p_notes&&r.attendance_required===true&&!r.cancelled&&!r.calendar_closure);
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
   for(const [key,entry] of pending){if(!teams.some(q=>q.team_id===key&&q.locations.some(l=>l.id===entry.data.p_location))){pending.delete(key);notice.delete(key);}}
   for(const [id,entry] of responsePending){if(!teams.some(q=>q.team_id===entry.data.p_team&&q.locations.some(l=>l.id===entry.site))){responsePending.delete(id);}}
   for(const [key,entry] of menuPending){if(!teams.some(q=>q.team_id===key&&q.locations.some(l=>l.id===entry.data.p_location))){menuPending.delete(key);menuNotice.delete(key);}}
   for(const [id,entry] of editPending){if(!teams.some(q=>q.team_id===entry.data.p_team&&q.locations.some(l=>l.id===entry.site))){editPending.delete(id);editNotice.delete(id);}}
   for(const [id,entry] of editNotice){if(!teams.some(q=>q.team_id===entry.team&&q.locations.some(l=>l.id===entry.site)))editNotice.delete(id);}
   if(!teams.length){fail('現在利用できる担当コーチの所属がありません。管理者にご確認ください。');return;}
   if(!teams.some(r=>r.team_id===team))team=teams[0].team_id;
   const t=teams.find(r=>r.team_id===team);const siteSet=new Set(t.locations.map(l=>l.id));const scope=[team,[...siteSet].sort().join(',')].join(':');
   shell();
   const label=el(root,'label','チーム'),select=el(label,'select');select.setAttribute('aria-label','担当チーム');
   for(const row of teams){const option=el(select,'option',row.team_name);option.value=row.team_id;}select.value=team;
   select.onchange=()=>{team=select.value;void load();};
   el(root,'p','担当拠点：'+(t.locations.map(l=>l.name).join('、')||'利用中の拠点なし'));
   btn(root,'担当情報を更新',()=>load());
   const join=el(root,'details');el(join,'summary','別のチームの招待を受ける');
   const joinBody=el(join,'div');let stopJoin;
   join.ontoggle=()=>{
    stopJoin?.dispose();joinBody.replaceChildren();
    if(!join.open||!alive(n))return;
    stopJoin=api.join(joinBody,{active:()=>alive(n)&&join.open,onAccepted:async id=>{
     if(!alive(n))return;
     const current=await api.teams();
     if(!alive(n))return;
     if(!current.some(r=>r.team_id===id)){fail('担当チームを確認できません。再確認してください。');return;}
     team=id;tab='events';await load();
    }});
   };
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
     if(p.status==='active')mountGuidance(card,p.athlete_id,n,team);
    }
   }else if(tab==='events'){
    if(rows.some(r=>!day(r.event_date)||!text(r.title)||typeof r.cancelled!=='boolean'||typeof r.calendar_closure!=='boolean'||(!siteSet.has(r.location_id)&&!(r.event_id===null&&r.location_id===null&&r.title==='チーム休み'&&r.calendar_closure===true&&r.notes===null)))||!unique(rows.filter(r=>r.event_id),r=>r.event_id))throw Error('Outside scope');
    // A lost POST response is not permission to send another request. Confirm
    // the exact new event from a fresh authorized read, including scope.
    const key=team;
    const held=pending.get(key);
    if(held&&!held.running&&held.data.p_date.startsWith(month)&&verified(rows,held.data)){
     pending.delete(key);notice.set(key,'練習予定を登録しました。');
    }
    const status=el(body,'p',notice.get(key)||'');status.setAttribute('role','status');
    const outstanding=pending.get(key);
    if(outstanding){
     el(body,'p',outstanding.running?'保存中です。':'保存結果が未確定です。同じ予定を再送せず、登録状況を確認してください。');
     if(!outstanding.running)btn(body,'登録状況を確認',()=>{month=outstanding.data.p_date.slice(0,7);void load();});
    }else{
     const create=el(body,'details');el(create,'summary','練習予定を登録');const form=el(create,'form');
     const field=(name,tag,type)=>{const l=el(form,'label',name);const x=el(l,tag);x.setAttribute('aria-label',name);if(type)x.type=type;return x;};
     const site=field('対象拠点','select');const empty=el(site,'option','拠点を選択');empty.value='';
     for(const l of t.locations){const opt=el(site,'option',l.name);opt.value=l.id;}
     if(t.locations.length===1)site.value=t.locations[0].id;site.required=true;
     const date=field('練習日','input','date');date.min=today;date.value=today.startsWith(month)?today:first;date.required=true;
     const title=field('予定名','input','text');title.value='練習';title.required=true;title.maxLength=120;
     const start=field('開始時刻','input','time');start.required=true;
     const end=field('終了時刻','input','time');end.required=true;
     const notes=field('メモ（任意）','textarea');notes.maxLength=2000;
     el(form,'p','登録曜日の選手が参加予定になります。設定が不明な場合は管理者にご確認ください。');
     const save=el(form,'button','登録する');save.type='submit';save.className='primary';
     const msg=el(form,'p');msg.setAttribute('role','status');
     form.onsubmit=async ev=>{
      ev.preventDefault();if(!alive(n)||pending.has(key))return;
      if(!siteSet.has(site.value)||!day(date.value)||date.value<today||!title.value.trim()||!start.value||!end.value||end.value<=start.value){msg.textContent='拠点・日付・時間を確認してください。';return;}
      const data={p_request:crypto.randomUUID(),p_event:crypto.randomUUID(),p_team:key,p_location:site.value,p_date:date.value,p_title:title.value.trim(),p_start:start.value,p_end:end.value,p_notes:notes.value.trim()||null};
      const entry={data,running:true};pending.set(key,entry);notice.delete(key);save.disabled=true;msg.textContent='保存中…';
      let dispatched=false;
      try{
       // Recheck assignment before dispatch. Database checks the live grant again.
       const now=await api.teams();
       if(!alive(n)){pending.delete(key);if(!disposed&&active()&&team===key)void load();return;}
       if(!now.some(q=>q.team_id===key&&q.locations.map(l=>l.id).sort().join(',')===[...siteSet].sort().join(','))){pending.delete(key);fail('担当拠点が変更されました。再確認してください。');return;}
       dispatched=true;
       const result=await api.createPractice(data);
       if(result!==data.p_event)throw Error('Unconfirmed event receipt');
      }catch(e){
       if(authDenied(e)){pending.delete(key);if(alive(n))fail('登録できませんでした。担当権限・練習曜日・参加選手の設定を管理者にご確認ください。');return;}
       if(!dispatched||['22023','PT409','23505'].includes(e?.code)){
        pending.delete(key);notice.set(key,!dispatched?'担当情報を確認できず登録していません。':'登録できませんでした。曜日設定・重複予定をご確認ください。');
        if(!disposed&&active()&&team===key){month=data.p_date.slice(0,7);void load();}return;
       }
      }
      entry.running=false;
      if(!alive(n)){
       // A refresh during a request must not leave stale controls visible.
       if(!disposed&&active()&&team===key)void load();return;
      }
      month=data.p_date.slice(0,7);void load();
     };
    }
   if(!rows.length)el(body,'p','この月の予定はありません。');
    for(const r of rows){
     const card=el(body,'article');card.className='item';const headline=el(card,'strong');
     const when=el(card,'p'),memo=el(card,'p');
     const updateCard=a=>{
      Object.assign(r,{title:a.title,start_time:a.start_time,end_time:a.end_time,notes:a.notes,cancelled:a.cancelled});
      headline.textContent=r.event_date+(r.end_date&&r.end_date!==r.event_date?'〜'+r.end_date:'')+' '+r.title+(r.cancelled?'（中止）':'');
      when.hidden=!r.location_name;when.textContent=[r.start_time?.slice(0,5),r.end_time?.slice(0,5),r.location_name].filter(Boolean).join(' ／ ');
      memo.hidden=!r.notes;memo.textContent=r.notes||'';
      if(r.cancelled)card.querySelector('.scoped-attendance315')?.remove();
     };updateCard(r);
     const editKey=[team,r.event_id].join(':');
     if(uuid(r.event_id)&&r.event_type==='practice'&&r.attendance_required&&!r.calendar_closure&&siteSet.has(r.location_id)&&
       ((!r.cancelled&&r.event_date>=today)||editPending.has(editKey)||editNotice.has(editKey))){
      mountPracticeEdit(card,r,editKey,team,siteSet,n,updateCard);
     }
     if(uuid(r.event_id)&&r.attendance_required&&!r.cancelled&&!r.calendar_closure){
      const details=el(card,'details');details.className='scoped-attendance315';el(details,'summary','登録済みの出欠を確認');const sub=el(details,'div');
      let v=0;
      const loadResponses=async()=>{
       const k=++v;sub.replaceChildren();if(!details.open||!alive(n))return;
       const check=()=>alive(n)&&k===v&&details.open&&details.isConnected;
       const eventTeam=team;
       const scopeMatches=rows=>rows.some(t=>t.team_id===eventTeam&&t.locations.map(l=>l.id).sort().join(',')===[...siteSet].sort().join(','));
       el(sub,'p','確認中…').setAttribute('role','status');
       try{
        const data=await api.responses(eventTeam,r.event_id);if(!check())return;
        const after=await api.teams();if(!check())return;
        if(!scopeMatches(after)){fail('担当拠点が変更されました。再確認してください。');return;}
        if(!Array.isArray(data)||!unique(data,a=>a.athlete_id)||data.some(a=>!uuid(a.athlete_id)||!text(a.athlete_name)||!['attending','absent','undecided'].includes(a.response_status)||typeof a.related_event_restricted!=='boolean'||typeof a.editable!=='boolean'||!timestamp(a.updated_at)||(a.reason!==null&&!text(a.reason))||(a.related_event_id!==null&&!uuid(a.related_event_id))||(a.related_event_restricted&&(a.reason!==null||a.related_event_id!==null||a.editable))||(a.editable&&a.related_event_id!==null)))throw Error();
        sub.replaceChildren();el(sub,'p','登録済みの回答だけを表示します。参加予定総数・実際の出席記録ではありません。');
        btn(sub,'出欠を再確認',loadResponses);
        for(const a of data){
         const row=el(sub,'div');row.className='scoped-response315';
         const line=el(row,'p',a.athlete_name+'：'+({attending:'参加予定',absent:'欠席',undecided:'回答未確定'}[a.response_status]));
         if(a.reason)el(line,'small',' '+a.reason);
         if(a.related_event_restricted)el(line,'small','（他拠点の関連情報は非表示）');
         const rowKey=[eventTeam,r.event_id,a.athlete_id].join(':');
         let held=responsePending.get(rowKey);
         if(held&&!held.running){
          if(held.rejected||!comparable(a,held.data)){
           const desired=a.response_status===held.data.p_status&&a.reason===held.data.p_reason;
           const exact=held.receipt===a.updated_at&&desired;
           el(row,'p',held.rejected?'変更できませんでした。最新の回答を表示しています。':exact?'出欠を更新しました。':desired?'現在の回答が入力内容と一致していることを確認しました。':'別の更新があります。最新の回答を確認してください。').setAttribute('role','status');
           responsePending.delete(rowKey);held=null;
          }
         }
         if(held){el(row,'p',held.running?'出欠を保存中です。':'出欠の保存結果が未確定です。再送せず「出欠を再確認」を押してください。').setAttribute('role','status');continue;}
         if(!a.editable||r.event_type!=='practice'||r.event_date<today||a.related_event_id!==null||a.related_event_restricted)continue;
         const edit=el(row,'details');el(edit,'summary','出欠を変更');const form=el(edit,'form');
         const field=(name,tag)=>{const l=el(form,'label',name);const x=el(l,tag);x.setAttribute('aria-label',name);return x;};
         const choice=field('参加予定','select');
         for(const [val,label] of [['attending','参加予定'],['absent','欠席']]){const o=el(choice,'option',label);o.value=val;}
         choice.value=a.response_status==='absent'?'absent':'attending';
         const reason=field('欠席理由','textarea');reason.maxLength=500;reason.value=a.reason||'';
         const updateReason=()=>{reason.parentElement.hidden=choice.value!=='absent';reason.required=choice.value==='absent';};choice.onchange=updateReason;updateReason();
         const save=el(form,'button','出欠を保存');save.type='submit';save.className='primary';
         const message=el(form,'p');message.setAttribute('role','status');
         form.onsubmit=async e=>{
          e.preventDefault();if(!check()||responsePending.has(rowKey))return;
          const value=choice.value,newReason=value==='absent'?reason.value.trim():null;
          if(!['attending','absent'].includes(value)||(value==='absent'&&(!newReason||newReason.length>500))){message.textContent='欠席理由を入力してください。';return;}
          if(value===a.response_status&&newReason===a.reason){message.textContent='変更はありません。';return;}
          const payload={p_team:eventTeam,p_event:r.event_id,p_athlete:a.athlete_id,p_expected_updated_at:a.updated_at,p_expected_status:a.response_status,p_expected_reason:a.reason,p_status:value,p_reason:newReason};
          const entry={data:payload,site:r.location_id,running:true};responsePending.set(rowKey,entry);save.disabled=true;message.textContent='保存中…';
          let sent=false;
          try{
           const latest=await api.teams();
           if(!check()){responsePending.delete(rowKey);return;}
           if(!scopeMatches(latest)){responsePending.delete(rowKey);fail('担当拠点が変更されました。再確認してください。');return;}
           sent=true;
           const receipt=await api.setResponse(payload);
           if(timestamp(receipt))entry.receipt=receipt;
          }catch(err){
           if(authDenied(err)){responsePending.delete(rowKey);if(check())fail('出欠を変更できませんでした。振替・担当権限は管理者にご確認ください。');return;}
           if(!sent||['PT409','22023','23505'].includes(err?.code))entry.rejected=true;
          }
          entry.running=false;
          if(check())void loadResponses();
         };
        }
        if(!data.length)el(sub,'p','登録済みの回答はありません。');
       }catch(e){if(!check())return;if(authDenied(e))fail('利用権限を確認できません。再確認してください。');else{sub.replaceChildren();el(sub,'p','出欠を取得できませんでした。いったん閉じて開き直してください。');}}
      };
      details.ontoggle=loadResponses;
     }
    }
   }else{
    if(rows.some(r=>!uuid(r.menu_id)||!day(r.training_date)||!text(r.detail)||r.draft===true)||!unique(rows,r=>r.menu_id))throw Error('Invalid menu');
    const key=team;
    const scopeMatches=values=>values.some(q=>q.team_id===key&&q.locations.map(l=>l.id).sort().join(',')===[...siteSet].sort().join(','));
    const held=menuPending.get(key);
    if(held&&!held.running){
     let result;
     try{result=await api.menuStatus(key,held.data.p_menu);}
     catch(err){if(!alive(n))return;if(authDenied(err)){fail('利用権限を確認できません。再確認してください。');return;}}
     if(!alive(n))return;
     const now=await api.teams();if(!alive(n))return;
     if(!scopeMatches(now)){fail('担当拠点が変更されました。再確認してください。');return;}
     if(menuVerified(result,held.data)){
      menuPending.delete(key);menuNotice.set(key,'練習メニューを配信しました。');
     }
    }
    el(body,'p',menuNotice.get(key)||'').setAttribute('role','status');
    const outstanding=menuPending.get(key);
    if(outstanding){
     el(body,'p',outstanding.running?'メニューを保存中です。':'メニューの配信結果が未確定です。同じ内容を再送せず、配信状況を確認してください。').setAttribute('role','status');
     if(!outstanding.running)btn(body,'配信状況を確認',()=>{month=outstanding.data.p_date.slice(0,7);void load();});
    }else{
     const roster=await api.roster(key);if(!alive(n))return;
     const now=await api.teams();if(!alive(n))return;
     if(!scopeMatches(now)){fail('担当拠点が変更されました。再確認してください。');return;}
     if(!rosterValid(roster,siteSet))throw Error('Outside scope');
     const create=el(body,'details');el(create,'summary','練習メニューを配信');const form=el(create,'form');
     const field=(name,tag,type)=>{const l=el(form,'label',name);const x=el(l,tag);x.setAttribute('aria-label',name);if(type)x.type=type;return x;};
     const site=field('配信拠点','select');const empty=el(site,'option','拠点を選択');empty.value='';
     for(const l of t.locations){const o=el(site,'option',l.name);o.value=l.id;}
     site.required=true;if(t.locations.length===1)site.value=t.locations[0].id;
     const date=field('メニュー日','input','date');date.min=today;date.value=today.startsWith(month)?today:first;date.required=true;
     const detail=field('練習内容','textarea');detail.required=true;detail.maxLength=10000;
     const notes=field('備考（任意）','textarea');notes.maxLength=2000;
     const targets=el(form,'fieldset');el(targets,'legend','対象選手');const count=el(targets,'p');count.setAttribute('aria-live','polite');
     const options=el(targets,'div');options.className='scoped-menu-targets315';
     const selected=()=>[...options.querySelectorAll('input:checked')].map(x=>x.value).sort();
     const msg=el(form,'p');msg.setAttribute('role','status');
     el(form,'p','選択した選手と紐付け済みの保護者だけに配信します。');
     const save=el(form,'button','選択した選手に配信');save.type='submit';save.className='primary';
     const update=()=>{const n=selected().length;count.textContent=n+'名選択';save.disabled=n===0;};
     const populate=()=>{options.replaceChildren();msg.textContent='';
      const people=roster.filter(r=>r.location_id===site.value&&r.status==='active');
      if(!people.length)el(options,'p',site.value?'この拠点の在籍選手がいません。':'先に拠点を選択してください。');
      for(const p of people){
       const l=el(options,'label');const c=el(l,'input');c.type='checkbox';c.value=p.athlete_id;
       el(l,'span',p.athlete_name+(p.grade?'（'+p.grade+'）':''));
       c.onchange=update;
      }
      update();
     };
     site.onchange=populate;populate();
     form.onsubmit=async ev=>{
      ev.preventDefault();if(!alive(n)||menuPending.has(key))return;
      const ids=selected(),bodyText=detail.value.trim(),memo=notes.value.trim()||null;
      if(!siteSet.has(site.value)||!day(date.value)||date.value<today||!bodyText||bodyText.length>10000||memo?.length>2000||!ids.length||!unique(ids,x=>x)){msg.textContent='拠点・日付・練習内容・対象選手を確認してください。';return;}
      const data={p_request:crypto.randomUUID(),p_menu:crypto.randomUUID(),p_team:key,p_location:site.value,p_date:date.value,p_detail:bodyText,p_notes:memo,p_athletes:ids};
      const entry={data,running:true};menuPending.set(key,entry);menuNotice.delete(key);save.disabled=true;msg.textContent='配信中…';
      let sent=false;
      try{
       const fresh=await api.roster(key);if(!alive(n)){menuPending.delete(key);if(!disposed&&active()&&team===key)void load();return;}
       const scopeNow=await api.teams();if(!alive(n)){menuPending.delete(key);if(!disposed&&active()&&team===key)void load();return;}
       if(!scopeMatches(scopeNow)||!rosterValid(fresh,siteSet)||ids.some(id=>!fresh.some(r=>r.athlete_id===id&&r.location_id===data.p_location&&r.status==='active'))){menuPending.delete(key);fail('担当拠点または対象選手の設定が変更されました。再確認してください。');return;}
       sent=true;
       const result=await api.publishMenu(data);
       if(result!==data.p_menu)throw Error('Unconfirmed menu receipt');
      }catch(e){
       if(authDenied(e)){menuPending.delete(key);if(alive(n))fail('配信できませんでした。担当拠点・対象選手・権限を管理者にご確認ください。');return;}
       if(!sent||['22023','PT409','23505'].includes(e?.code)){
        menuPending.delete(key);menuNotice.set(key,!sent?'対象選手を確認できず配信していません。':'配信できませんでした。対象選手・重複メニューをご確認ください。');
        if(!disposed&&active()&&team===key)void load();return;
       }
      }
      entry.running=false;
      if(!disposed&&active()&&team===key){month=data.p_date.slice(0,7);void load();}
     };
    }
    if(!rows.length)el(body,'p','この月の担当練習メニューはありません。');
    for(const r of rows){const card=el(body,'article');card.className='item';el(card,'strong',r.training_date);el(card,'p',r.detail);if(r.notes)el(card,'p',r.notes);}
   }
  }catch(e){if(alive(n))fail(authDenied(e)?'利用権限を確認できません。管理者にご確認ください。':'担当情報を取得できませんでした。再確認してください。');}
 }
 // The detail is requested explicitly; legacy practice rows are read-only
 // here. The same-session pending receipt survives tab/background changes,
 // and is cleared at logout or scope loss by the parent integration.
 function mountGuidance(card,athlete,n,key){
  const panel=el(card,'details');el(panel,'summary','練習日誌・競技記録と指導');
  const content=el(panel,'div');let turn=0;
  panel.ontoggle=async()=>{
   const seq=++turn,current=()=>alive(n)&&key===team&&seq===turn&&panel.open;
   content.replaceChildren();if(!current())return;
   content.textContent='記録を確認しています…';
   try{
    const rows=await api.progress(key,athlete);
    if(!current())return;
    if(!Array.isArray(rows)||!unique(rows,r=>r.kind+':'+r.item_id)||rows.some(r=>
      r.team_id!==key||r.athlete_id!==athlete||!uuid(r.item_id)||!uuid(r.grant_id)||
      r.grant_id!==rows[0].grant_id||!['diary','record'].includes(r.kind)||!day(r.day)||!text(r.summary)))throw Error('Scope');
    content.replaceChildren();
    if(!rows.length){content.textContent='表示できる記録がありません。';return;}
    el(content,'p','直近の練習日誌と承認済みの競技記録を各30件まで表示します。');
    for(const r of rows){
     const item=el(content,'details');
     el(item,'summary',r.day+' ／ '+(r.kind==='diary'?'練習日誌':'競技記録'));
     el(item,'p',r.summary);
     const field=el(el(item,'label','選手への指導コメント'),'textarea');field.maxLength=1600;
     const status=el(item,'p');status.setAttribute('role','status');
     let payload=null;
     const send=btn(item,'コメントを送る',async()=>{
      if(!current()||send.disabled||!field.value.trim())return;
      payload??={p_team:key,p_athlete:athlete,p_grant:r.grant_id,p_kind:r.kind,p_item:r.item_id,
       p_body:field.value.trim(),p_request:crypto.randomUUID()};
      send.disabled=true;field.readOnly=true;
      try{
       const receipt=await api.guide(payload);if(!current())return;
       if(receipt!==payload.p_request)throw Error('Receipt');
       status.textContent='指導コメントを送りました。';
      }catch(e){
       if(!current())return;
       if(authDenied(e)){fail('担当権限を確認できません。');return;}
       status.textContent='送信結果を確認できません。同じ内容で再確認できます。';
       send.textContent='同じ送信を再確認';send.disabled=false;
      }
     });
    }
   }catch{if(current())fail('担当選手の記録を確認できません。');}
  };
 }
 function mountPracticeEdit(card,r,key,eventTeam,siteSet,n,updateCard){
  const details=el(card,'details');details.className='scoped-practice-edit315';el(details,'summary','予定の変更・中止');const sub=el(details,'div');
  let turn=0;
  const scopeMatches=rows=>rows.some(t=>t.team_id===eventTeam&&t.locations.map(l=>l.id).sort().join(',')===[...siteSet].sort().join(','));
  const timeraw=v=>v===null||(typeof v==='string'&&/^(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d(?:\.\d{1,6})?$/.test(v));
  const normalized=v=>v===null?null:(v.length===5?v+':00':v).replace(/(\.\d*?[1-9])0+$/,'$1').replace(/\.0+$/,'');
  const sameTime=(a,b)=>normalized(a)===normalized(b);
  const sameDesired=(a,p)=>a.title===p.p_title&&sameTime(a.start_time,p.p_start)&&sameTime(a.end_time,p.p_end)&&a.notes===p.p_notes&&a.cancelled===p.p_cancel;
  const stateValid=a=>a&&a.event_id===r.event_id&&a.location_id===r.location_id&&a.event_date===r.event_date&&text(a.title)&&timeraw(a.start_time)&&timeraw(a.end_time)&&
   (a.notes===null||text(a.notes))&&Number.isSafeInteger(a.revision)&&a.revision>=0&&[a.cancelled,a.editable,a.time_editable,a.cancellable,a.confirmed_request].every(v=>typeof v==='boolean')&&
   (!a.cancelled||(!a.editable&&!a.time_editable&&!a.cancellable))&&(!a.time_editable||a.editable);
  const matches=(a,b)=>a.revision===b.revision&&sameDesired(a,{p_title:b.title,p_start:b.start_time,p_end:b.end_time,p_notes:b.notes,p_cancel:b.cancelled});
  const remember=message=>editNotice.set(key,{team:eventTeam,site:r.location_id,message});
  const read=async(request=null)=>api.practiceEditState(eventTeam,r.event_id,request);
  const loadEdit=async()=>{
   const k=++turn;sub.replaceChildren();if(!details.open||!alive(n))return;
   const check=()=>alive(n)&&k===turn&&details.open;
   el(sub,'p','予定を確認しています…').setAttribute('role','status');
   try{
    let held=editPending.get(key);const rows=await read(held?.data.p_request||null);if(!check())return;
    const scopes=await api.teams();if(!check())return;
    if(!scopeMatches(scopes)){fail('担当拠点が変更されました。再確認してください。');return;}
    if(!Array.isArray(rows)||rows.length>1||(rows.length===1&&!stateValid(rows[0])))throw Error('Invalid edit state');
    sub.replaceChildren();
    if(!rows.length){el(sub,'p',held?'保存結果を確認できません。管理者にご確認ください。':'この予定の変更・中止は管理者にご相談ください。').setAttribute('role','status');if(held)btn(sub,'保存結果を再確認',loadEdit);return;}
    const a=rows[0];let draft=null,showState=true;
    if(a.confirmed_request&&!held)throw Error('Unrequested edit confirmation');
    const confirmed=held&&a.confirmed_request&&a.revision===held.data.p_expected_revision+1&&sameDesired(a,held.data)&&
     (held.receipt===undefined||held.receipt===a.revision);
    if(a.confirmed_request&&!confirmed)showState=false;
    if(held&&!held.running){
     if(confirmed){
      editPending.delete(key);remember(held.data.p_cancel?'練習を中止しました。':'予定を変更しました。');held=null;
     }else if(a.confirmed_request){showState=false;}else if(held.rejected||a.revision>held.data.p_expected_revision){
      draft=held.data;editPending.delete(key);remember(held.rejected?'変更できませんでした。最新の予定をご確認ください。':'別の更新があります。最新の予定をご確認ください。');held=null;
     }
    }
    if(showState)updateCard(a);
    if(editNotice.has(key)){el(sub,'p',editNotice.get(key).message).setAttribute('role','status');editNotice.delete(key);}
    if(held){
     el(sub,'p',held.running?'予定を保存中です。':'予定の保存結果が未確定です。再送せず、保存結果を再確認してください。').setAttribute('role','status');
     if(!held.running)btn(sub,'保存結果を再確認',loadEdit);
     return;
    }
    if(a.cancelled){el(sub,'p','中止済みの予定です。');return;}
    if(a.event_date<today){el(sub,'p','過去の予定は変更できません。');return;}
    el(sub,'p','日付・拠点と出欠・振替は維持します。');
    if(!a.time_editable&&a.editable)el(sub,'p','振替の申請中は時間を変更できません。');
    if(!a.cancellable)el(sub,'p','振替の申請・承認状況などを管理者にご確認ください。中止はできません。');
    let busy=false;
    const submit=async(payload,msg,button)=>{
     if(!check()||busy||editPending.has(key))return;
     if(sameDesired(a,payload)){msg.textContent='変更はありません。';return;}
     busy=true;button.disabled=true;msg.textContent='最新の予定を確認しています…';
     let sent=false;
     const entry={data:payload,site:r.location_id,running:true};
     editPending.set(key,entry);editNotice.delete(key);
     try{
      const before=await api.teams();if(!check()){if(editPending.get(key)===entry)editPending.delete(key);return;}
      if(!scopeMatches(before)){editPending.delete(key);fail('担当拠点が変更されました。再確認してください。');return;}
      const fresh=await read();if(!check()){if(editPending.get(key)===entry)editPending.delete(key);return;}
      const after=await api.teams();if(!check()){if(editPending.get(key)===entry)editPending.delete(key);return;}
      if(!scopeMatches(after)){editPending.delete(key);fail('担当拠点が変更されました。再確認してください。');return;}
      if(!Array.isArray(fresh)||fresh.length!==1||!stateValid(fresh[0])||fresh[0].confirmed_request||!matches(fresh[0],a)||
       (payload.p_cancel?!fresh[0].cancellable:(!fresh[0].editable||(!fresh[0].time_editable&&(!sameTime(payload.p_start,a.start_time)||!sameTime(payload.p_end,a.end_time)))))){
       entry.rejected=true;throw Error('Practice changed');
      }
      sent=true;msg.textContent='保存中…';
      const receipt=await api.updatePractice(payload);
      if(Number.isSafeInteger(receipt)&&receipt===payload.p_expected_revision+1)entry.receipt=receipt;
     }catch(err){
      if(authDenied(err)){if(editPending.get(key)===entry)editPending.delete(key);if(check())fail('予定を変更できません。担当権限を管理者にご確認ください。');return;}
      if(!sent||['22023','PT409','23505'].includes(err?.code))entry.rejected=true;
     }
     entry.running=false;busy=false;
     if(editPending.get(key)!==entry)return;
     if(check())void load();
     else if(!disposed&&active()&&team===eventTeam)void load();
    };
    const base=()=>({p_request:crypto.randomUUID(),p_team:eventTeam,p_event:r.event_id,p_expected_revision:a.revision});
    if(a.editable){
     const form=el(sub,'form');
     const field=(name,tag,type)=>{const l=el(form,'label',name.replace(/^変更後の/,''));const x=el(l,tag);x.setAttribute('aria-label',name);if(type)x.type=type;return x;};
     const title=field('変更後の予定名','input','text');title.maxLength=120;title.required=true;title.value=a.title;
     const start=field('変更後の開始時刻','input','time'),end=field('変更後の終了時刻','input','time');
     for(const [field,value] of [[start,a.start_time],[end,a.end_time]]){field.step='any';field.value=value||'';field.required=a.time_editable;field.disabled=!a.time_editable;}
     const originalStart=start.value,originalEnd=end.value;
     const notes=field('変更後のメモ（任意）','textarea');notes.maxLength=2000;notes.value=a.notes||'';
     if(draft&&!draft.p_cancel)btn(form,'入力内容を戻す',()=>{
      title.value=draft.p_title;notes.value=draft.p_notes||'';
      if(a.time_editable){start.value=draft.p_start||'';end.value=draft.p_end||'';}
     });
     const save=el(form,'button','変更を保存');save.type='submit';save.className='primary';
     const message=el(form,'p');message.setAttribute('role','status');
     form.onsubmit=e=>{
      e.preventDefault();
      const value=title.value.trim(),pstart=start.value===originalStart?a.start_time:normalized(start.value),pend=end.value===originalEnd?a.end_time:normalized(end.value);
      if(!value||!pstart||!pend||normalized(pend)<=normalized(pstart)){message.textContent='予定名と開始・終了時刻をご確認ください。';return;}
      void submit({...base(),p_title:value,p_start:pstart,p_end:pend,p_notes:notes.value.trim()||null,p_cancel:false},message,save);
     };
    }
    if(a.cancellable){
     const cancel=el(sub,'details');el(cancel,'summary','練習を中止');el(cancel,'p','対象の選手・保護者に中止を通知します。中止後は元に戻せません。振替先が中止になっても承認・欠席の履歴は残ります。');
     const message=el(cancel,'p');message.setAttribute('role','status');
     const b=btn(cancel,'中止を確定',()=>submit({...base(),p_title:a.title,p_start:a.start_time,p_end:a.end_time,p_notes:a.notes,p_cancel:true},message,b));b.classList.add('cancel-practice315');
    }
    if(!a.editable&&!a.cancellable)el(sub,'p','この予定は現在変更できません。');
    btn(sub,'最新の予定を再確認',()=>load());
   }catch(err){if(!check())return;if(authDenied(err))fail('利用権限を確認できません。再確認してください。');else{sub.replaceChildren();el(sub,'p','予定を取得できませんでした。').setAttribute('role','status');btn(sub,'予定を再確認',loadEdit);}}
  };
  details.ontoggle=loadEdit;
  if(editPending.has(key)||editNotice.has(key))details.open=true;
 }
 function dispose(){disposed=true;generation++;root.replaceChildren();}
 void load();
 return {dispose,refresh:()=>load()};
}
