import {readActiveRosterSummaryV1} from './chat-recipient-roster-v1.mjs';
// Beta live scoped contact. No credentials, message contents, or pending IDs are persisted.
export const scopesV1=Object.freeze({
 broadcast:'全体一斉連絡',athlete_direct:'選手個別',athlete_campus:'拠点別選手',athlete_all:'選手全体',
 parent_direct:'保護者個別',parent_campus:'拠点別保護者',parent_all:'保護者全体',
});
const needsTarget=scope=>scope.endsWith('_direct')||scope.endsWith('_campus');
const directScope=scope=>scope.endsWith('_direct');
const groupScope=scope=>['athlete_all','athlete_campus','parent_all','parent_campus'].includes(scope);
const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const bodyValid=body=>body.length>0&&[...body].length<=2000;
const timestamp=new Intl.DateTimeFormat('ja-JP',{timeZone:'Asia/Tokyo',dateStyle:'medium',timeStyle:'short'});

export function mountScopedChatLive(root,{request,getSession,getMemberships,pending=new Map(),onUnreadChange=()=>{},initialUnread=false}){
 const doc=root.ownerDocument,session=getSession();
 const el=(tag,content)=>{const node=doc.createElement(tag);if(content!==undefined)node.textContent=content;return node;};
 const button=text=>{const b=el('button',text);b.type='button';return b;};
 const option=(v,l)=>{const opt=el('option',l);opt.value=v;return opt;};
 const select=label=>{const node=el('select');node.setAttribute('aria-label',label);return node;};
 const live=()=>{const node=el('p');node.setAttribute('role','status');return node;};
 const teams=select('チャットのチーム'),frame=el('section');
 const membership=()=>getMemberships().filter(x=>uuid.test(x.teams?.id??''));
 const roleFor=id=>['coach','athlete','parent'].find(role=>membership().some(x=>x.teams.id===id&&x.role===role));
 for(const m of membership())if(!Array.from(teams.options).some(opt=>opt.value===m.teams.id))
  teams.add(option(m.teams.id,m.teams.name));
 const teamLabel=el('label','チーム');teamLabel.append(teams);
 root.classList.add('scoped-chat-live-v1');root.replaceChildren(el('h3','チームチャット'),el('p','コーチからの連絡と返信です。選手向けと保護者向けの連絡は分けて表示します。以前の全体チャットは下の履歴で確認できます。'),teamLabel,frame);
 let generation=0,focusInboxCurrent=null;
 const timedRequest=async(path,opts={})=>{
  const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),30_000);
  try{return await request(path,{...opts,signal:controller.signal});}
  finally{clearTimeout(timer);}
 };
 const rpc=(name,payload)=>timedRequest('/rest/v1/rpc/'+name,{method:'POST',body:JSON.stringify(payload)});
 const settingPath=team=>'/rest/v1/teams?select=id,direct_chat_enabled&id=eq.'+encodeURIComponent(team);
 const settingValue=(rows,team)=>{if(!Array.isArray(rows)||rows.length!==1||rows[0].id!==team||typeof rows[0].direct_chat_enabled!=='boolean')throw Error('Invalid setting response');return rows[0].direct_chat_enabled;};
 const readSetting=async team=>settingValue(await timedRequest(settingPath(team)),team);
 const ready=async team=>{
  const result=await rpc('get_chat_dispatch_receipt_v1',{p_team:team,p_id:crypto.randomUUID()});
  if(typeof result!=='boolean')throw Error('Chat API unavailable');
 };
 async function open(notice="",focusUnread=false){
  const g=++generation,team=teams.value,role=roleFor(team);teams.disabled=false;
  const current=()=>g===generation&&root.isConnected&&getSession()===session&&teams.value===team&&role===roleFor(team);
  focusInboxCurrent=null;frame.replaceChildren();if(!session||!role){frame.append('利用できる所属がありません。');return;}
  frame.append(el('p','チャットの利用状況を確認しています…'));
  try{await ready(team);}
  catch{if(current()){
    const retry=button('チャットを読み直す');retry.onclick=()=>open();
    frame.replaceChildren(el('p','チャットを利用できません。通信・チームへの登録状況を確認してください。'),retry);
   }return;}
  if(!current())return;
  frame.replaceChildren();
  const refresh=button('チャットを更新'),older=button('以前の連絡を表示'),inbox=el('div'),status=live(),pendingPanel=el('section'),noticeLine=live();
  const historyHeading=el('h4','受信・送信履歴');historyHeading.tabIndex=-1;let jumpPending=focusUnread,jumpBudget=2,loadOlderForUnread=false,lastUnread=null;
  noticeLine.textContent=typeof notice==='string'?notice:'';
  frame.append(noticeLine,pendingPanel);
  const settingPanel=el('section'),settingStatus=live(),settingHelp=el('p'),settingFeedback=live();
  settingPanel.className='scoped-chat-card-v1';
  let direct=null,settingBusy=false,desired=null,settingDraft=false,settingConflict=false,settingUncertain=false;
  const settingSelect=select('個別連絡の設定'),settingSave=button('個別連絡の設定を保存'),settingReload=button('個別連絡の設定を確認');
  settingSelect.add(option('false','OFF：個別連絡を使わない'));settingSelect.add(option('true','ON：個別連絡を使う'));
  settingPanel.append(el('h4',role==='coach'?'個別連絡の設定':'個別返信'),settingStatus,settingHelp);
  if(role==='coach'){
   const label=el('label','このチームの個別連絡');label.append(settingSelect);
   settingPanel.append(label,settingSave);
  }
  if(role==='coach')settingPanel.append(settingReload,settingFeedback);
  frame.append(settingPanel);
  function paintSetting(){
   settingStatus.textContent=direct===null?'現在の設定：確認できていません':direct?'現在の設定：ON（個別連絡あり）':'現在の設定：OFF（個別連絡なし）';
   settingHelp.textContent='ONにするとコーチから選手・保護者への個別連絡と、送信元コーチへの個別返信を利用できます。選手同士・保護者同士の個別チャットはできません。役割別グループ返信は別の設定です。';
   if(role!=='coach')settingHelp.textContent=direct===false?'個別返信はチームの設定で利用できません。グループ返信は、コーチが許可した連絡で利用できます。':direct===true?'コーチが送った連絡に個別返信できます。グループ返信はコーチが許可した連絡のみです。':'個別返信の利用状況を確認できません。設定を確認してください。';
   settingSelect.disabled=settingBusy||direct===null||settingUncertain;
   if(desired!==null)settingSelect.value=String(desired);
   settingSave.disabled=settingBusy||direct===null||settingUncertain||desired===null||desired===direct||blocked();
   settingReload.disabled=settingBusy;
   teams.disabled=settingBusy;
   notifyControls();
  }
  async function reloadSetting(){
   if(!current()||settingBusy)return;
   settingBusy=true;paintSetting();settingFeedback.textContent='設定を確認中…';
   try{
    const value=await readSetting(team);
    if(!current())return;
    direct=value;
    if(settingUncertain){
     settingFeedback.textContent=value===desired?'設定が保存されたことを確認しました。':'現在の設定を確認しました。変更する場合はもう一度保存を押してください。';
     settingDraft=value!==desired;settingUncertain=false;
    }else{
     settingFeedback.textContent=settingConflict?'現在の設定を確認しました。変更する場合はもう一度保存を押してください。':'設定を確認しました。';
    }
    settingConflict=false;
    if(!settingDraft)desired=value;
   }catch{if(current()){direct=null;settingFeedback.textContent='設定を確認できません。通信・所属権限を確認してからもう一度確認してください。';}}
   finally{if(current()){settingBusy=false;paintSetting();}}
  }
  settingSelect.onchange=()=>{desired=settingSelect.value==='true';settingDraft=desired!==direct;settingFeedback.textContent='';paintSetting();};
  settingReload.onclick=async()=>{await reloadSetting();if(current())loadInbox(false);};
  settingSave.onclick=async()=>{
   if(!current()||role!=='coach'||settingSave.disabled)return;
   const expected=direct,wanted=desired;
   settingBusy=true;settingFeedback.textContent='設定を保存中…';paintSetting();
   let patchResult=null;
   try{
    patchResult=settingValue(await timedRequest(settingPath(team)+'&direct_chat_enabled=eq.'+String(expected),{method:'PATCH',prefer:'return=representation',body:JSON.stringify({direct_chat_enabled:wanted})}),team);
   }catch{/* Never send another PATCH automatically. Read current state instead. */}
   try{
    if(!current())return;
    const value=await readSetting(team);
    if(!current())return;
    direct=value;settingDraft=value!==wanted;settingUncertain=false;
    if(value===wanted){settingFeedback.textContent=patchResult===wanted?'設定を保存しました。':'保存後の設定が希望どおりであることを確認しました。';desired=value;}
    else {settingConflict=true;settingFeedback.textContent='設定が変更されたか、保存できませんでした。現在の設定を確認しました。変更する場合は改めて保存してください。';}
   }catch{if(current()){direct=null;settingUncertain=true;settingFeedback.textContent='保存結果を確認できません。再送せず「個別連絡の設定を確認」を押してください。';}}
   finally{if(current()){settingBusy=false;paintSetting();loadInbox(false);}}
  };
  const currentPending=()=>[...pending.entries()].find(([,entry])=>entry.team===team);
  const blocked=()=>Boolean(currentPending());
  const controlsListeners=new Set(),inboxControls=new Set();
  const notifyControls=()=>{for(const f of [...controlsListeners,...inboxControls])f();};
  controlsListeners.add(()=>{settingSave.disabled=settingBusy||direct===null||settingUncertain||desired===null||desired===direct||blocked();});
  function clearAttempt(key,attempt){if(pending.get(key)===attempt){pending.delete(key);notifyControls();showPending();}}
  function beginAttempt(key,name,args,description){
   if(blocked())return null;
   const attempt={id:crypto.randomUUID(),team,name,args:null,saving:true,description};
   attempt.args=Object.freeze({...args,p_id:attempt.id});
   pending.set(key,attempt);notifyControls();showPending();return attempt;
  }
  function settleAttempt(key,attempt){
   if(pending.get(key)===attempt){attempt.saving=false;notifyControls();showPending();}
  }
  function showPending(){
   if(!current())return;
   pendingPanel.replaceChildren();const entry=currentPending();
   if(!entry)return;
   const [key,attempt]=entry;
   if(attempt.saving){pendingPanel.append(el('p','送信処理中です。'));return;}
   const feedback=live(),check=button('送信結果を確認する'),retry=button('同じ内容・宛先で再試行する');
   retry.hidden=true;
   const savedBody=el('p',attempt.args.p_body);savedBody.style.whiteSpace='pre-wrap';savedBody.style.overflowWrap='anywhere';
   pendingPanel.append(el('p','前回の送信結果が未確認です。新しく送信する前に確認してください。'),el('strong',attempt.description),savedBody,check,retry,feedback);
   const alive=()=>current()&&pending.get(key)===attempt&&check.isConnected;
   check.onclick=async()=>{
    if(!alive()||check.disabled)return;check.disabled=true;retry.hidden=true;feedback.textContent='送信履歴を確認中…';
    try{
     const confirmed=await rpc('get_chat_dispatch_receipt_v1',{p_team:team,p_id:attempt.id});
     if(!alive())return;
     if(confirmed===true){pending.delete(key);open('送信済みと確認できました。もう一度送る必要はありません。');return;}
     if(confirmed!==false)throw Error('Invalid receipt');
     feedback.textContent='送信済みの記録を確認できませんでした。時間を置いて確認するか、同じ内容と宛先で再試行できます。自動では再送しません。';
     retry.hidden=false;
    }catch{if(alive())feedback.textContent='送信結果を確認できません。通信や所属権限を確認してください。';}
    finally{if(alive())check.disabled=false;}
   };
   retry.onclick=async()=>{
    if(!alive()||retry.hidden||retry.disabled||check.disabled)return;
    retry.disabled=check.disabled=true;attempt.saving=true;feedback.textContent='同じ内容・宛先で再試行中…';
    try{
     const sent=await rpc(attempt.name,attempt.args);
     if(sent===true){if(pending.get(key)===attempt)pending.delete(key);if(current())open('送信済みと確認できました。');return;}
     if(alive())feedback.textContent='送信結果を確認できませんでした。再度、送信履歴を確認してください。';
    }catch(err){if(alive()){
     if(err?.code==='40001'){pending.delete(key);open('宛先が変わりました。送信先を選び直してください。');return;}
     feedback.textContent='送信結果を確認できませんでした。再度、送信履歴を確認してください。';
    }}finally{if(pending.get(key)===attempt)attempt.saving=false;if(alive()){retry.hidden=true;retry.disabled=check.disabled=false;}}
   };
  }
  showPending();
  older.hidden=true;
  const displayed=new Set(),readControls=new Map();
  let cursor=null,lookahead=null,feed=0,pageIds=[],readBusy=false,inboxLoading=false,unconfirmedRead=null;
  const unreadStatus=live(),readStatus=live(),markPage=button('このページの未読を既読にする'),checkRead=button('既読の反映を確認する');
  markPage.hidden=checkRead.hidden=true;
  function updateReadButtons(){
   const pendingRead=readBusy||inboxLoading||unconfirmedRead!==null;
   for(const item of readControls.values())item.button.disabled=pendingRead;
   markPage.hidden=!pageIds.some(id=>readControls.get(id)?.unread===true);
   markPage.disabled=pendingRead;checkRead.hidden=!unconfirmedRead;
   checkRead.disabled=readBusy||inboxLoading;
  }
  async function readUnread(ids){
   const result=await rpc('get_chat_unread_v1',{p_team:team,p_ids:ids});
   if(!Number.isInteger(result?.count)||result.count<0||result.count>1000||
     !Array.isArray(result.unread_ids)||!Array.isArray(result.visible_ids)||
     new Set(result.unread_ids).size!==result.unread_ids.length||new Set(result.visible_ids).size!==result.visible_ids.length||
     result.visible_ids.some(id=>!ids.includes(id))||result.unread_ids.some(id=>!result.visible_ids.includes(id)))throw Error('Invalid unread response');
   return result;
  }
  function revealUnread(){
   if(!current())return false;
   const item=[...readControls.values()].find(entry=>entry.unread&&entry.visible&&entry.card.isConnected);
   if(!item)return false;
   item.card.tabIndex=-1;item.card.focus({preventScroll:true});item.card.scrollIntoView({block:'start'});return true;
  }
  function revealHistory(){if(current()){historyHeading.focus({preventScroll:true});historyHeading.scrollIntoView({block:'start'});}}
  focusInboxCurrent=()=>{
   if(!current())return;
   if(revealUnread())return;
   if(inboxLoading){jumpPending=true;return;}
   revealHistory();
   if(lastUnread>0&&!older.hidden&&!readBusy){jumpPending=true;jumpBudget=2;loadInbox(true);}
  };
  function finishUnreadJump(result){
   if(!jumpPending)return;
   if(revealUnread()){jumpPending=false;return;}
   if(result.count>0&&!older.hidden&&jumpBudget>0){jumpBudget--;loadOlderForUnread=true;return;}
   jumpPending=false;revealHistory();
   if(result.count>0)noticeLine.textContent='未読はさらに以前の連絡にある場合があります。「以前の連絡を表示」で確認できます。';
  }
  function paintUnread(ids,result){
   lastUnread=result.count;
   unreadStatus.textContent='このチームの未読：'+(result.count===1000?'1,000件以上':result.count+'件');
   for(const id of ids){
    const item=readControls.get(id);if(!item)continue;
    item.unread=result.unread_ids.includes(id);item.visible=result.visible_ids.includes(id);
    item.badge.hidden=!item.unread;item.button.hidden=!item.unread;
   }
   updateReadButtons();onUnreadChange();finishUnreadJump(result);
  }
  async function checkMarked(ids){
   try{
    const result=await readUnread(ids);
    if(!current())return;
    paintUnread(ids,result);unconfirmedRead=null;
    if(ids.some(id=>!result.visible_ids.includes(id))){
     readStatus.textContent='現在の閲覧範囲が変わりました。連絡を読み直します。';readBusy=false;loadInbox(false);return;
    }
    readStatus.textContent=ids.some(id=>result.unread_ids.includes(id))?'未読の連絡が残っています。必要ならもう一度既読にしてください。':'既読の反映を確認しました。';
   }catch{
    if(current()){unconfirmedRead=ids;readStatus.textContent='既読の反映を確認できません。「既読の反映を確認する」を押してください。自動で再送はしません。';}
   }finally{if(current()){readBusy=false;updateReadButtons();}}
  }
  async function markRead(ids){
   if(!current()||readBusy||inboxLoading||unconfirmedRead||!ids.length||ids.length>30||ids.some(id=>readControls.get(id)?.unread!==true))return;
   readBusy=true;unconfirmedRead=ids;updateReadButtons();readStatus.textContent='既読にしています…';
   try{await rpc('mark_chat_read_v1',{p_team:team,p_ids:ids});}catch{/* Read back only. */}
   if(current())await checkMarked(ids);
  }
  markPage.onclick=()=>markRead(pageIds.filter(id=>readControls.get(id)?.unread===true));
  checkRead.onclick=()=>{if(!current()||readBusy||inboxLoading||!unconfirmedRead)return;readBusy=true;updateReadButtons();checkMarked(unconfirmedRead);};

  const timeKey=v=>{const ms=Date.parse(v),digits=/\.(\d{1,6})(?:Z|[+-]\d{2}:?\d{2})$/i.exec(v)?.[1]??'';return ms*1000+Number(digits.padEnd(6,'0').slice(3));};
  const before=(a,b)=>timeKey(a.created_at)>timeKey(b.created_at)||(timeKey(a.created_at)===timeKey(b.created_at)&&a.id>b.id);
  async function loadInbox(append=false){
   if(readBusy)return;
   const turn=++feed,tail=append?cursor:null,visible=()=>current()&&turn===feed;
   inboxLoading=true;updateReadButtons();refresh.disabled=older.disabled=true;status.textContent='取得中…';
   if(!append){inbox.replaceChildren();inboxControls.clear();displayed.clear();readControls.clear();pageIds=[];cursor=null;lookahead=null;older.hidden=true;markPage.hidden=true;unreadStatus.textContent='';readStatus.textContent='';}
   try{
    try{await ready(team);}catch{
     if(visible()){
      const retry=button('チャットを読み直す');retry.onclick=()=>open();
      ++generation;frame.replaceChildren(el('p','チャットの利用状況を確認できません。再取得してください。'),retry);
     }return;
    }
    if(!visible())return;
    const rows=await rpc('list_chat_dispatch_v1',{p_team:team,p_before:tail?.created_at??null,p_cursor:tail?.id??null});
    if(!visible())return;
    if(!Array.isArray(rows)||rows.length>31||rows.some(row=>!uuid.test(row?.id)||typeof row.body!=='string'||!Number.isFinite(Date.parse(row.created_at))
      ||(!Object.hasOwn(scopesV1,row.scope)&&!['coach_reply','group_reply'].includes(row.scope))
      ||!['coach','athlete','parent'].includes(row.author_role)||typeof row.mine!=='boolean'
      ||(row.team_id!=null&&row.team_id!==team)||displayed.has(row.id)))throw Error('Invalid messages');
    if(new Set(rows.map(r=>r.id)).size!==rows.length||rows.some((r,i)=>i>0&&!before(rows[i-1],r))
      ||(append&&(!rows.length||!lookahead||rows[0].id!==lookahead.id||rows[0].created_at!==lookahead.created_at||!before(tail,rows[0]))))throw Error('Invalid history continuation');
    lookahead=rows[30]??null;
    const visibleRows=rows.slice(0,30);pageIds=visibleRows.map(r=>r.id);
    for(const row of visibleRows){
     if(displayed.has(row.id))continue;
     displayed.add(row.id);
     const card=el('article');card.className='scoped-chat-card-v1';const kind=scopesV1[row.scope]??(row.scope==='group_reply'?'役割別グループへの返信':'コーチへの個別返信');
     const text=el('p',row.body);text.style.whiteSpace='pre-wrap';text.style.overflowWrap='anywhere';
     card.append(el('h4',kind+(row.target_label?' ／ '+row.target_label:'')),el('p',(row.mine?'自分':row.author_label??({coach:'コーチ',athlete:'選手',parent:'保護者'})[row.author_role]??'送信者')+' ／ '+timestamp.format(new Date(row.created_at))),
      text);
     if(!row.mine&&!row.withdrawn){
      const badge=el('strong','未読'),mark=button('既読にする');
      badge.className='scoped-unread-label-v1';badge.hidden=mark.hidden=true;
      mark.onclick=()=>markRead([row.id]);card.prepend(badge);card.append(mark);
      readControls.set(row.id,{card,badge,button:mark,unread:false,visible:false});
     }


     if(role!=='coach'&&direct===true&&row.can_reply===true&&!row.mine&&row.author_role==='coach'&&!row.reply_to){
      const details=el('details'),summary=el('summary','送信元コーチに個別返信');
      const form=el('form'),entry=el('textarea'),submit=el('button','コーチだけに返信する'),feedback=live();
      form.addEventListener('submit',async e=>{
       e.preventDefault();const body=entry.value.trim(),activeCard=()=>current()&&card.isConnected;
       if(!activeCard()||!bodyValid(body)||submit.disabled||blocked())return;
       const key=JSON.stringify([team,'reply',row.id,body]);
       const attempt=beginAttempt(key,'reply_chat_dispatch_v1',{p_team:team,p_to:row.id,p_body:body},'送信元コーチへの個別返信');if(!attempt)return;
       entry.disabled=submit.disabled=true;feedback.textContent='送信中…';
       try{
        const result=await rpc('reply_chat_dispatch_v1',{p_team:team,p_to:row.id,p_id:attempt.id,p_body:body});
        if(result===true)clearAttempt(key,attempt);
        if(!activeCard())return;
        if(result!==true)throw Error('Unconfirmed reply');
        entry.value='';feedback.textContent='コーチだけに返信しました。';
       }catch{if(activeCard())feedback.textContent='返信結果を確認できません。上の「送信結果を確認する」から確認してください。';}
       finally{settleAttempt(key,attempt);if(activeCard()){entry.disabled=false;submit.disabled=blocked();}}
      });
      entry.required=true;entry.maxLength=2000;entry.setAttribute('aria-label','コーチへの個別返信');submit.type='submit';
      form.append(entry,submit,feedback);details.append(summary,form);card.append(details);inboxControls.add(()=>{if(card.isConnected)submit.disabled=blocked();});submit.disabled=blocked();
     }
     if(row.can_group_reply===true&&groupScope(row.scope)&&!row.reply_to){
      const details=el('details'),summary=el('summary','このグループに返信'),form=el('form');
      const entry=el('textarea'),verify=button('グループ返信の宛先を確認'),send=el('button','確認したグループへ返信'),feedback=live();
      const args={p_team:team,p_to:row.id};
      const alive=()=>current()&&card.isConnected&&details.open;
      let audience=null,busy=false,revision=0;
      const controls=()=>{entry.disabled=verify.disabled=busy;send.disabled=busy||blocked()||!audience||!bodyValid(entry.value.trim());};
      entry.required=true;entry.maxLength=2000;entry.setAttribute('aria-label','グループへの返信');
      send.type='submit';inboxControls.add(()=>{if(card.isConnected)controls();});controls();entry.oninput=controls;
      details.ontoggle=()=>{if(!details.open){revision++;audience=null;feedback.textContent='';controls();}};
      verify.onclick=async()=>{
       if(!alive()||busy)return;
       const turn=++revision;busy=true;audience=null;controls();feedback.textContent='宛先を確認中…';
       try{
        const data=await rpc('preview_chat_group_v1',args);
        if(!alive()||turn!==revision)return;
        if(!Number.isInteger(data?.count)||data.count<0||!(/^[0-9a-f]{64}$/).test(data.stamp))throw Error('Invalid group audience');
        if(!data.count){feedback.textContent='送信できる相手がいません。';return;}
        audience=data.stamp;feedback.textContent='このグループだけに返信します：'+data.count+'人'+(role==='coach'?'':'（コーチ含む）');
       }catch{if(alive()&&turn===revision)feedback.textContent='グループの宛先を確認できませんでした。';}
       finally{busy=false;if(current()&&card.isConnected)controls();}
      };
      form.onsubmit=async e=>{
       e.preventDefault();
       if(!alive()||send.disabled)return;
       const body=entry.value.trim(),key=JSON.stringify([team,'group',row.id,body]);
       const attempt=beginAttempt(key,'reply_chat_group_v1',{...args,p_body:body,p_stamp:audience},'役割別グループへの返信');if(!attempt)return;
       const turn=revision;
       busy=true;controls();feedback.textContent='送信中…';
       try{
        const sent=await rpc(attempt.name,attempt.args);
        if(sent===true)clearAttempt(key,attempt);
        if(!alive()||turn!==revision)return;
        if(sent!==true)throw Error('Unconfirmed group reply');
        entry.value='';audience=null;feedback.textContent='グループに返信しました。';
       }catch(err){
        if(err?.code==='40001')clearAttempt(key,attempt);
        if(!alive()||turn!==revision)return;
        if(err?.code==='40001'){audience=null;feedback.textContent='グループの宛先が変わりました。送信前に再確認してください。';}
        else feedback.textContent='返信結果を確認できません。上の「送信結果を確認する」から確認してください。';
       }finally{settleAttempt(key,attempt);busy=false;if(current()&&card.isConnected)controls();}
      };
      form.append(entry,verify,send,feedback);details.append(summary,form);card.append(details);
     }
     if(role==='coach'&&row.can_withdraw===true){
      const action=button('グループの投稿を取り下げる'),feedback=live();
      card.append(action,feedback);
      action.onclick=async()=>{
       if(!current()||action.disabled||!confirm('この返信をグループ画面から取り下げますか？'))return;
       action.disabled=true;
       try{
        const saved=await rpc('withdraw_chat_group_reply_v1',{p_team:team,p_id:row.id});
        if(!current()||!card.isConnected)return;
        if(saved!==true)throw Error('Unconfirmed withdrawal');
        await loadInbox(false);
       }catch{if(current()&&card.isConnected)feedback.textContent='取り下げを確認できませんでした。';}
       finally{if(current()&&card.isConnected)action.disabled=false;}
      };
     }
     inbox.append(card);
    }
    cursor=visibleRows.at(-1)??tail;older.hidden=rows.length<=30;
    try{
     const unread=await readUnread(pageIds);
     if(visible())paintUnread(pageIds,unread);
    }catch{if(visible()){unreadStatus.textContent='未読状態を確認できません。チャットを更新してください。';markPage.hidden=true;if(jumpPending){jumpPending=false;revealHistory();}}}

    status.textContent=displayed.size?'':'新しい連絡はありません。';
   }catch{if(visible()){inbox.replaceChildren();inboxControls.clear();displayed.clear();readControls.clear();pageIds=[];unreadStatus.textContent='';markPage.hidden=true;cursor=null;lookahead=null;older.hidden=true;status.textContent='連絡を取得できませんでした。更新して確認してください。';if(jumpPending){jumpPending=false;revealHistory();}}}
   finally{if(visible()){inboxLoading=false;updateReadButtons();refresh.disabled=older.disabled=false;if(loadOlderForUnread){loadOlderForUnread=false;queueMicrotask(()=>{if(visible()&&jumpPending&&!older.hidden&&!readBusy)loadInbox(true);});}}}
  }
  refresh.onclick=async()=>{if(readBusy)return;showPending();await reloadSetting();if(current()){if(unconfirmedRead){readBusy=true;updateReadButtons();await checkMarked(unconfirmedRead);}if(current())loadInbox(false);}};older.onclick=()=>loadInbox(true);

  if(role==='coach'){
   const form=el('form'),scope=select('送信先の種類'),target=select('個人または拠点'),moreTargets=button('次の候補を読み込む');
   const scopeLabel=el('label','送信先の種類'),targetLabel=el('label','個人または拠点'),messageLabel=el('label','連絡文');scopeLabel.append(scope);targetLabel.append(target);
   const allow=el('input'),allowLabel=el('label');allow.type='checkbox';allowLabel.hidden=true;
   allowLabel.append(allow,doc.createTextNode('この連絡にグループ返信を許可する'));
   const message=el('textarea'),verify=button('宛先を確認する'),send=el('button','確認した宛先へ送信'),info=live(),result=live();
   const rosterInfo=live();rosterInfo.className='chat-recipient-roster-v1';rosterInfo.hidden=true;
   let rosterController=null;
   function clearRoster(){rosterController?.abort();rosterController=null;rosterInfo.hidden=true;rosterInfo.replaceChildren();}
   async function showRoster(t,recipientCount){
    clearRoster();const controller=new AbortController();rosterController=controller;
    const visible=()=>current()&&turn===t&&scope.value==='athlete_all'&&rosterController===controller;
    const timer=setTimeout(()=>controller.abort(),6000);
    rosterInfo.hidden=false;rosterInfo.textContent='在籍選手の登録状況を確認中…';
    try{
     const data=await readActiveRosterSummaryV1({request,team,signal:controller.signal});
     if(!visible())return;
     if(!data||data.registered-data.unlinked<recipientCount){rosterInfo.textContent='在籍選手の登録数はこの画面では確認できません。上の受信可能人数をご確認ください。';return;}
     const a=el('span','在籍選手の登録 '+data.registered+'人'),b=el('span','アカウント未連携 '+data.unlinked+'人');
     const explanation=el('small','未連携の選手は招待コードで参加すると連絡を受信できます。受信人数は上の宛先確認結果が優先です。');
     rosterInfo.replaceChildren(a,b,el('span','今回の受信対象 '+recipientCount+'人'),explanation);
    }catch{if(visible())rosterInfo.textContent='在籍選手の登録状況を確認できません。上の受信可能人数をご確認ください。';}
    finally{clearTimeout(timer);if(rosterController===controller)rosterController=null;}
   }

   scope.add(option('','送信先を選択'));
   for(const [k,label] of Object.entries(scopesV1))scope.add(option(k,label));
   targetLabel.hidden=target.hidden=moreTargets.hidden=true;send.disabled=true;send.type='submit';
   message.setAttribute('aria-label','連絡文');message.required=true;message.maxLength=2000;messageLabel.append(message);
   let stamp=null,targetCursor=null,turn=0,busy=false,targetLoading=false,checking=false;
   const payload=()=>({p_team:team,p_scope:scope.value,p_subject:needsTarget(scope.value)?target.value:null});
   const valid=()=>Object.hasOwn(scopesV1,scope.value)&&(!directScope(scope.value)||direct===true&&!settingBusy)&&(!needsTarget(scope.value)||uuid.test(target.value));
   const canSend=()=>valid()&&stamp&&bodyValid(message.value.trim())&&!busy&&!targetLoading&&!checking&&!blocked();
   function controls(){
    for(const opt of scope.options)if(directScope(opt.value))opt.disabled=direct!==true||settingBusy;
    if(directScope(scope.value)&&direct!==true&&!busy){
     scope.value='';targetLabel.hidden=target.hidden=moreTargets.hidden=true;
     ++turn;stamp=null;targetLoading=checking=false;clearRoster();
     info.textContent='個別連絡を使うにはチーム設定をONにしてください。';
    }
    scope.disabled=target.disabled=message.disabled=allow.disabled=busy;
    moreTargets.disabled=busy||targetLoading;
    verify.disabled=!valid()||busy||targetLoading||checking;
    send.disabled=!canSend();
   }
   function clearAudience(){++turn;stamp=null;targetLoading=checking=false;clearRoster();info.textContent='';controls();}
   async function loadTargets(append=false){
    targetLabel.hidden=target.hidden=!needsTarget(scope.value);
    if(!append){target.replaceChildren(option('','選択してください'));targetCursor=null;moreTargets.hidden=true;}
    if(target.hidden||directScope(scope.value)&&direct!==true)return;
    const t=turn,s=scope.value,visible=()=>current()&&turn===t&&scope.value===s;
    targetLoading=true;controls();info.textContent='候補を取得中…';
    try{
     const rows=await rpc('list_chat_targets_v1',{p_team:team,p_scope:s,p_after:append?targetCursor:null});
     if(!visible())return;
     if(!Array.isArray(rows)||rows.length>31||rows.some(row=>!uuid.test(row?.id)||typeof row.label!=='string'))throw Error('Invalid contacts');
     const first=rows.slice(0,30);
     for(const row of first)if(!Array.from(target.options).some(opt=>opt.value===row.id))target.add(option(row.id,row.label));
     targetCursor=first.at(-1)?.id??targetCursor;moreTargets.hidden=rows.length<=30;
     info.textContent=target.options.length>1?'':'対象がありません。';
    }catch(err){if(visible())info.textContent=err?.code==='42501'?'個別連絡の設定、または所属権限を確認してください。':'宛先候補を取得できませんでした。送信先を選び直してください。';}
    finally{if(visible()){targetLoading=false;controls();}}
   }
   scope.onchange=()=>{allow.checked=false;allowLabel.hidden=!groupScope(scope.value);clearAudience();result.textContent='';loadTargets();};
   target.onchange=()=>{clearAudience();result.textContent='';};
   moreTargets.onclick=()=>loadTargets(true);
   message.oninput=controls;
   verify.onclick=async()=>{
    if(!current()||verify.disabled)return;
    const t=++turn,args=payload(),visible=()=>current()&&turn===t;
    checking=true;stamp=null;clearRoster();controls();info.textContent='宛先を確認中…';
    try{
     const result=await rpc('preview_chat_dispatch_v1',args);
     if(!visible())return;
     if(!Number.isInteger(result?.count)||result.count<0||!(/^[0-9a-f]{64}$/).test(result.stamp))throw Error('Invalid audience');
     if(result.count===0){info.textContent='受信できるアカウントがありません。招待コードによるチーム参加状況を確認してください。';if(args.p_scope==='athlete_all')void showRoster(t,result.count);return;}
     stamp=result.stamp;
     info.textContent='宛先：'+scopesV1[args.p_scope]+(args.p_subject?' ／ '+target.selectedOptions[0].textContent:'')+' ／ '+result.count+'人';
     info.textContent+='（受信できるアカウント数。ログイン中かどうかは関係ありません。）';
     if(args.p_scope==='athlete_all')void showRoster(t,result.count);
     else info.textContent+=' 未連携の選手や保護者は含みません。';
    }catch{if(visible())info.textContent='宛先を確認できませんでした。もう一度確認してください。';}
    finally{if(visible()){checking=false;controls();}}
   };
   form.onsubmit=async e=>{
    e.preventDefault();
    if(!current()||!canSend())return;
    const args=payload(),body=message.value.trim(),discussion=groupScope(args.p_scope)&&allow.checked;
    const key=JSON.stringify([team,args.p_scope,args.p_subject,body,discussion]);
    const attempt=beginAttempt(key,'send_chat_dispatch_v1',{...args,p_body:body,p_stamp:stamp,p_discussion:discussion},scopesV1[args.p_scope]+(args.p_subject?' ／ '+target.selectedOptions[0].textContent:''));if(!attempt)return;
    busy=true;controls();result.textContent='送信中…';
    try{
     const sent=await rpc(attempt.name,attempt.args);
     if(sent===true)clearAttempt(key,attempt);
     if(!current())return;
     if(sent!==true)throw Error('Unconfirmed send');
     message.value='';clearAudience();result.textContent='送信しました。';loadInbox(false);
    }catch(err){
     if(err?.code==='40001')clearAttempt(key,attempt);
     if(!current())return;
     if(err?.code==='40001'){clearAudience();result.textContent='宛先が変わったため送信していません。もう一度、宛先を確認してください。';}
     else result.textContent='送信結果を確認できません。上の「送信結果を確認する」から確認してください。';
    }finally{settleAttempt(key,attempt);if(current()){busy=false;controls();}}
   };
   form.className='scoped-chat-compose-v1';form.append(el('h4','連絡を書く'),scopeLabel,targetLabel,moreTargets,allowLabel,verify,info,rosterInfo,messageLabel,send,result);frame.append(form);controlsListeners.add(controls);controls();
  }
  frame.append(historyHeading,refresh,unreadStatus,markPage,checkRead,readStatus,status,inbox,older);paintSetting();await reloadSetting();if(current())loadInbox();
 }
 teams.onchange=()=>open();
 async function start(){
  if(!initialUnread||teams.options.length<=1){open('',initialUnread);return;}
  // Only an explicit unread jump checks up to eight current membership teams,
  // using the existing count-only RPC. No bodies, automatic read, or persisted IDs.
  const turn=generation,items=[...teams.options].slice(0,8);
  frame.textContent='未読のあるチームを確認中…';
  const counts=await Promise.all(items.map(async opt=>{
   const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),4500);
   try{
    const result=await request('/rest/v1/rpc/get_chat_unread_v1',{method:'POST',body:JSON.stringify({p_team:opt.value,p_ids:[]}),signal:controller.signal});
    if(!Number.isInteger(result?.count)||result.count<0||result.count>1000||!Array.isArray(result.unread_ids)||result.unread_ids.length||!Array.isArray(result.visible_ids)||result.visible_ids.length)throw Error('Invalid count');
    return {opt,count:result.count};
   }catch{return {opt,count:null};}finally{clearTimeout(timer);}
  }));
  if(turn!==generation||getSession()!==session||!root.isConnected)return;
  for(const {opt,count} of counts){if(count!==null&&count>0)opt.textContent+='（確認時未読 '+(count===1000?'1,000件以上':count+'件')+'）';}
  const target=counts.find(r=>r.count>0);
  if(target&&roleFor(target.opt.value))teams.value=target.opt.value;
  open(!target&&counts.some(r=>r.count===null)?'未読のチームを確認できませんでした。チームを選択してご確認ください。':'',true);
 }
 start();
 const dispose=()=>{generation++;focusInboxCurrent=null;teams.onchange=null;root.replaceChildren();};
 dispose.focusInbox=()=>focusInboxCurrent?.();
 return dispose;
}
