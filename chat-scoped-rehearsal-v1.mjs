// Isolated rehearsal only. No credentials, message contents, or pending IDs are persisted.
export const scopesV1=Object.freeze({
 broadcast:'全体一斉連絡',athlete_direct:'選手個別',athlete_campus:'拠点別選手',athlete_all:'選手全体',
 parent_direct:'保護者個別',parent_campus:'拠点別保護者',parent_all:'保護者全体',
});
const needsTarget=scope=>scope.endsWith('_direct')||scope.endsWith('_campus');
const groupScope=scope=>['athlete_all','athlete_campus','parent_all','parent_campus'].includes(scope);
const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const bodyValid=body=>body.length>0&&[...body].length<=2000;
const timestamp=new Intl.DateTimeFormat('ja-JP',{timeZone:'Asia/Tokyo',dateStyle:'medium',timeStyle:'short'});

export function mountScopedChatRehearsal(root,{request,getSession,getMemberships,pending=new Map(),intro='架空データで確認する画面です。旧チャットの履歴・投票・ノートは引き続き確認できます。'}){
 const doc=root.ownerDocument,session=getSession();
 const el=(tag,content)=>{const node=doc.createElement(tag);if(content!==undefined)node.textContent=content;return node;};
 const button=text=>{const b=el('button',text);b.type='button';return b;};
 const option=(v,l)=>{const opt=el('option',l);opt.value=v;return opt;};
 const select=label=>{const node=el('select');node.setAttribute('aria-label',label);return node;};
 const live=()=>{const node=el('p');node.setAttribute('role','status');return node;};
 const teams=select('新しい連絡のチーム'),frame=el('section');
 const membership=()=>getMemberships().filter(x=>uuid.test(x.teams?.id??''));
 const roleFor=id=>['coach','athlete','parent'].find(role=>membership().some(x=>x.teams.id===id&&x.role===role));
 for(const m of membership())if(!Array.from(teams.options).some(opt=>opt.value===m.teams.id))
  teams.add(option(m.teams.id,m.teams.name));
 root.replaceChildren(el('h3','新しい連絡（検証用）'),el('p',intro),teams,frame);
 let generation=0;
 const rpc=(name,payload)=>request('/rest/v1/rpc/'+name,{method:'POST',body:JSON.stringify(payload)});
 function open(){
  const g=++generation,team=teams.value,role=roleFor(team);
  const current=()=>g===generation&&root.isConnected&&getSession()===session&&teams.value===team&&role===roleFor(team);
  frame.replaceChildren();if(!session||!role){frame.append('利用できる所属がありません。');return;}
  const refresh=button('新しい連絡を更新'),older=button('以前の連絡を表示'),inbox=el('div'),status=live();
  older.hidden=true;
  const displayed=new Set();
  let cursor=null,feed=0;
  async function loadInbox(append=false){
   const turn=++feed,tail=append?cursor:null,visible=()=>current()&&turn===feed;
   refresh.disabled=older.disabled=true;status.textContent='取得中…';
   if(!append){inbox.replaceChildren();displayed.clear();cursor=null;older.hidden=true;}
   try{
    const rows=await rpc('list_chat_dispatch_v1',{p_team:team,p_before:tail?.created_at??null,p_cursor:tail?.id??null});
    if(!visible())return;
    if(!Array.isArray(rows)||rows.length>31||rows.some(row=>!uuid.test(row?.id)||typeof row.body!=='string'||!Number.isFinite(Date.parse(row.created_at))))throw Error('Invalid messages');
    const visibleRows=rows.slice(0,30);
    for(const row of visibleRows){
     if(displayed.has(row.id))continue;
     displayed.add(row.id);
     const card=el('article'),kind=scopesV1[row.scope]??(row.scope==='group_reply'?'役割別グループへの返信':'コーチへの個別返信');
     const text=el('p',row.body);text.style.whiteSpace='pre-wrap';text.style.overflowWrap='anywhere';
     card.append(el('h4',kind+(row.target_label?' ／ '+row.target_label:'')),el('p',(row.mine?'自分':row.author_label??({coach:'コーチ',athlete:'選手',parent:'保護者'})[row.author_role]??'送信者')+' ／ '+timestamp.format(new Date(row.created_at))),
      text);
     if(row.mine)for(const [key,value] of pending)if(value.id===row.id)pending.delete(key);
     if(role!=='coach'&&row.can_reply===true&&!row.mine&&row.author_role==='coach'&&!row.reply_to){
      const details=el('details'),summary=el('summary','送信元コーチに個別返信');
      const form=el('form'),entry=el('textarea'),submit=el('button','コーチだけに返信する'),feedback=live();
      form.addEventListener('submit',async e=>{
       e.preventDefault();const body=entry.value.trim(),activeCard=()=>current()&&card.isConnected;
       if(!activeCard()||!bodyValid(body)||submit.disabled)return;
       const key=JSON.stringify([team,'reply',row.id,body]);
       const attempt=pending.get(key)??{id:crypto.randomUUID()};
       pending.set(key,attempt);entry.disabled=submit.disabled=true;feedback.textContent='送信中…';
       try{
        const result=await rpc('reply_chat_dispatch_v1',{p_team:team,p_to:row.id,p_id:attempt.id,p_body:body});
        if(result===true)pending.delete(key);
        if(!activeCard())return;
        if(result!==true)throw Error('Unconfirmed reply');
        entry.value='';feedback.textContent='コーチだけに返信しました。';
       }catch{if(activeCard())feedback.textContent='返信結果を確認できません。内容を変えずに再試行できます。';}
       finally{if(activeCard())entry.disabled=submit.disabled=false;}
      });
      entry.required=true;entry.maxLength=2000;entry.setAttribute('aria-label','コーチへの個別返信');submit.type='submit';
      form.append(entry,submit,feedback);details.append(summary,form);card.append(details);
     }
     if(row.can_group_reply===true&&groupScope(row.scope)&&!row.reply_to){
      const details=el('details'),summary=el('summary','このグループに返信'),form=el('form');
      const entry=el('textarea'),verify=button('グループ返信の宛先を確認'),send=el('button','確認したグループへ返信'),feedback=live();
      const args={p_team:team,p_to:row.id};
      const alive=()=>current()&&card.isConnected&&details.open;
      let audience=null,busy=false,revision=0;
      const controls=()=>{entry.disabled=verify.disabled=busy;send.disabled=busy||!audience||!bodyValid(entry.value.trim());};
      entry.required=true;entry.maxLength=2000;entry.setAttribute('aria-label','グループへの返信');
      send.type='submit';controls();entry.oninput=controls;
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
       const body=entry.value.trim(),key=JSON.stringify([team,'group',row.id,body]),attempt=pending.get(key)??{id:crypto.randomUUID(),stamp:audience};
       if(attempt.stamp!==audience){feedback.textContent='前回の結果が不明です。送信履歴を確認してください。';return;}
       const turn=revision;
       pending.set(key,attempt);busy=true;controls();feedback.textContent='送信中…';
       try{
        const sent=await rpc('reply_chat_group_v1',{...args,p_id:attempt.id,p_body:body,p_stamp:attempt.stamp});
        if(sent===true)pending.delete(key);
        if(!alive()||turn!==revision)return;
        if(sent!==true)throw Error('Unconfirmed group reply');
        entry.value='';audience=null;feedback.textContent='グループに返信しました。';
       }catch(err){
        if(err?.code==='40001')pending.delete(key);
        if(!alive()||turn!==revision)return;
        if(err?.code==='40001'){audience=null;feedback.textContent='グループの宛先が変わりました。送信前に再確認してください。';}
        else feedback.textContent='返信結果を確認できません。内容を変えずに再試行できます。';
       }finally{busy=false;if(current()&&card.isConnected)controls();}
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
    status.textContent=displayed.size?'':'新しい連絡はありません。';
   }catch{if(visible()){inbox.replaceChildren();displayed.clear();cursor=null;older.hidden=true;status.textContent='連絡を取得できませんでした。更新して確認してください。';}}
   finally{if(visible())refresh.disabled=older.disabled=false;}
  }
  refresh.onclick=()=>loadInbox(false);older.onclick=()=>loadInbox(true);

  if(role==='coach'){
   const form=el('form'),scope=select('送信先の種類'),target=select('個人または拠点'),moreTargets=button('次の候補を読み込む');
   const allow=el('input'),allowLabel=el('label');allow.type='checkbox';allowLabel.hidden=true;
   allowLabel.append(allow,doc.createTextNode('この連絡にグループ返信を許可する'));
   const message=el('textarea'),verify=button('宛先を確認する'),send=el('button','確認した宛先へ送信'),info=live(),result=live();
   scope.add(option('','送信先を選択'));
   for(const [k,label] of Object.entries(scopesV1))scope.add(option(k,label));
   target.hidden=moreTargets.hidden=true;send.disabled=true;send.type='submit';
   message.setAttribute('aria-label','連絡文');message.required=true;message.maxLength=2000;
   let stamp=null,targetCursor=null,turn=0,busy=false,targetLoading=false,checking=false;
   const payload=()=>({p_team:team,p_scope:scope.value,p_subject:needsTarget(scope.value)?target.value:null});
   const valid=()=>Object.hasOwn(scopesV1,scope.value)&&(!needsTarget(scope.value)||uuid.test(target.value));
   const canSend=()=>valid()&&stamp&&bodyValid(message.value.trim())&&!busy&&!targetLoading&&!checking;
   function controls(){
    scope.disabled=target.disabled=message.disabled=allow.disabled=busy;
    moreTargets.disabled=busy||targetLoading;
    verify.disabled=!valid()||busy||targetLoading||checking;
    send.disabled=!canSend();
   }
   function clearAudience(){++turn;stamp=null;targetLoading=checking=false;info.textContent='';controls();}
   async function loadTargets(append=false){
    target.hidden=!needsTarget(scope.value);
    if(!append){target.replaceChildren(option('','選択してください'));targetCursor=null;moreTargets.hidden=true;}
    if(target.hidden)return;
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
    checking=true;stamp=null;controls();info.textContent='宛先を確認中…';
    try{
     const result=await rpc('preview_chat_dispatch_v1',args);
     if(!visible())return;
     if(!Number.isInteger(result?.count)||result.count<0||!(/^[0-9a-f]{64}$/).test(result.stamp))throw Error('Invalid audience');
     if(result.count===0){info.textContent='送信できる相手がいません。';return;}
     stamp=result.stamp;
     info.textContent='宛先：'+scopesV1[args.p_scope]+(args.p_subject?' ／ '+target.selectedOptions[0].textContent:'')+' ／ '+result.count+'人';
    }catch{if(visible())info.textContent='宛先を確認できませんでした。もう一度確認してください。';}
    finally{if(visible()){checking=false;controls();}}
   };
   form.onsubmit=async e=>{
    e.preventDefault();
    if(!current()||!canSend())return;
    const args=payload(),body=message.value.trim(),discussion=groupScope(args.p_scope)&&allow.checked;
    const key=JSON.stringify([team,args.p_scope,args.p_subject,body,discussion]);
    const attempt=pending.get(key)??{id:crypto.randomUUID(),stamp};
    if(attempt.stamp!==stamp){result.textContent='前回の結果が不明です。送信履歴を確認してください。';return;}
    pending.set(key,attempt);busy=true;controls();result.textContent='送信中…';
    try{
     const sent=await rpc('send_chat_dispatch_v1',{...args,p_id:attempt.id,p_body:body,p_stamp:attempt.stamp,p_discussion:discussion});
     if(sent===true)pending.delete(key);
     if(!current())return;
     if(sent!==true)throw Error('Unconfirmed send');
     message.value='';clearAudience();result.textContent='送信しました。';loadInbox(false);
    }catch(err){
     if(err?.code==='40001')pending.delete(key);
     if(!current())return;
     if(err?.code==='40001'){clearAudience();result.textContent='宛先が変わったため送信していません。もう一度、宛先を確認してください。';}
     else result.textContent='送信結果を確認できません。内容を変えずに再試行できます。';
    }finally{if(current()){busy=false;controls();}}
   };
   form.append(scope,target,moreTargets,allowLabel,verify,info,message,send,result);frame.append(form);controls();
  }
  frame.append(refresh,status,inbox,older);loadInbox();
 }
 teams.onchange=open;open();
 return ()=>{generation++;teams.onchange=null;root.replaceChildren();};
}
