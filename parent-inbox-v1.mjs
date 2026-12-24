const japaneseTime = new Intl.DateTimeFormat('ja-JP',{
  timeZone:'Asia/Tokyo',year:'numeric',month:'long',day:'numeric',hour:'2-digit',minute:'2-digit',hourCycle:'h23'
});
function append(parent,tag,text){
  const node=parent.ownerDocument.createElement(tag);
  if(text)node.textContent=text;
  parent.append(node);
  return node;
}
export function renderParentInbox(root,state,{refresh,mark,setUnreadOnly,loadMore}={}){
  root.replaceChildren();
  const status=append(root,'p',{
    loading:'通知を読み込んでいます…',
    error:'通知を読み込めませんでした。通信を確認して「通知を読み直す」を押してください。',
    denied:'通知を表示できません。ログインや所属をご確認ください。',
    ready:state.rows?.length?'新しい順に通知を表示しています。':'あなた宛ての通知はまだありません。チーム全体のお知らせは「チームからのお知らせ」で確認できます。'
  }[state.kind]);
  status.setAttribute('role','status');
  if(state.kind!=='ready')return;
  const pending=state.pendingIds||new Set();
  if(pending.size){const info=append(root,'p','既読の結果を確認中の通知が'+pending.size+'件あります。通知を読み直して確認してください。');info.setAttribute('role','status');}
  const cards=[];
  let filter, applyFilter;
  if(state.rows.length){
    const label=append(root,'label');
    label.style.cssText='display:flex;align-items:center;gap:.55rem;min-height:44px;width:fit-content;cursor:pointer';
    filter=append(label,'input');
    filter.type='checkbox';filter.checked=!!state.unreadOnly;
    filter.style.cssText='width:1.2em;height:1.2em;margin:0;flex:none';
    append(label,'span','未読だけ表示');
    const filterStatus=append(root,'p');filterStatus.setAttribute('role','status');
    status.hidden=true;
    applyFilter=()=>{
      const unread=cards.filter(({row})=>!row.read_at).length;
      for(const {row,card} of cards)card.hidden=filter.checked&&!!row.read_at;
      filterStatus.textContent=filter.checked
        ? (unread ? '表示中の通知に未読が'+unread+'件あります。' : '表示中の通知に未読はありません。既読の通知を見るには「未読だけ表示」を外してください。')
        : (state.rows.length+'件を新しい順に表示しています。'+(unread?'（未読 '+unread+'件）':''));
    };
    filter.onchange=()=>{setUnreadOnly?.(filter.checked);applyFilter();};
  }
  let focusHeading;
  for(const row of state.rows){
    const card=append(root,'article');
    cards.push({row,card});
    card.className='item';
    card.style.overflowWrap='anywhere';
    const heading=append(card,'h3',row.title);
    heading.tabIndex=-1;
    heading.style.fontSize='1rem';
    append(card,'p',row.read_at?'既読':'未読');
    if(row.body){
      const body=String(row.body);
      if(body.length>180){
        append(card,'p',body.slice(0,180)+'…').style.whiteSpace='pre-wrap';
        const detail=append(card,'details'),summary=append(detail,'summary','全文を読む');
        summary.style.minHeight='44px';summary.setAttribute('aria-label','全文を読む：'+row.title);
        append(detail,'p',body).style.whiteSpace='pre-wrap';
      }else append(card,'p',body).style.whiteSpace='pre-wrap';
    }
    const meta=append(card,'small',row.teams?.name||'');
    if(row.teams?.name)meta.append(' ／ ');
    const date=new Date(row.created_at??NaN);
    if(Number.isFinite(date.valueOf()))append(meta,'time',japaneseTime.format(date)).dateTime=date.toISOString();
    else meta.append('日時は未表示');
    if(state.focusId===row.id&&(!filter?.checked||!row.read_at))focusHeading=heading;
    if(row.read_at)continue;
    const button=append(card,'button','既読にする');
    button.type='button';button.className='soft';button.style.minHeight='44px';
    button.setAttribute('aria-label','既読にする：'+row.title);
    button.disabled=pending.has(row.id);
    const result=append(card,'p');result.setAttribute('role','status');result.tabIndex=-1;
    if(pending.has(row.id))result.textContent='既読にできたか確認できません。「通知を読み直す」で確認してください。';
    button.onclick=async()=>{
      if(button.disabled||!root.contains(button))return;
      button.disabled=true;
      result.textContent='既読を登録しています…';
      try{
        if(await mark(row.id,()=>root.contains(button))===false&&root.contains(button)){
          result.textContent='登録中の通知です。「通知を読み直す」で確認してください。';
          result.focus();
        }
      }catch{
        if(!root.contains(button))return;
        result.textContent='既読にできたか確認できません。「通知を読み直す」で確認してください。';
        result.focus();
      }
    };
  }
  applyFilter?.();
  if(state.hasMore??state.rows.length===50){
    append(root,'p','表示対象は取得済みの通知です。過去の通知は追加で読み込めます。');
    const more=append(root,'button',state.moreLoading?'読み込み中…':'前の通知をさらに表示');more.type='button';more.className='soft';more.style.minHeight='44px';more.disabled=!!state.moreLoading;
    more.onclick=()=>loadMore?.();
  }
  if(state.pageError)append(root,'p',state.pageError).setAttribute('role','status');
  if(state.focusId)(focusHeading||filter||refresh)?.focus();
}
