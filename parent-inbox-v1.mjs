const japaneseTime = new Intl.DateTimeFormat('ja-JP',{
  timeZone:'Asia/Tokyo',year:'numeric',month:'long',day:'numeric',hour:'2-digit',minute:'2-digit',hourCycle:'h23'
});
function append(parent,tag,text){
  const node=parent.ownerDocument.createElement(tag);
  if(text)node.textContent=text;
  parent.append(node);
  return node;
}
export function renderParentInbox(root,state,{refresh,mark}={}){
  root.replaceChildren();
  const status=append(root,'p',{
    loading:'通知を読み込んでいます…',
    error:'通知を読み込めませんでした。通信を確認して「通知を読み直す」を押してください。',
    ready:state.rows?.length?'新しい順に通知を表示しています。':'あなた宛ての通知はまだありません。チーム全体のお知らせは「チームからのお知らせ」で確認できます。'
  }[state.kind]);
  status.setAttribute('role','status');
  if(state.kind!=='ready')return;
  for(const row of state.rows){
    const card=append(root,'article');
    card.className='item';
    card.style.overflowWrap='anywhere';
    const heading=append(card,'h3',row.title);
    heading.tabIndex=-1;
    heading.style.fontSize='1rem';
    append(card,'p',row.read_at?'既読':'未読');
    if(row.body)append(card,'p',row.body).style.whiteSpace='pre-wrap';
    const meta=append(card,'small',row.teams?.name||'');
    if(row.teams?.name)meta.append(' ／ ');
    const date=new Date(row.created_at??NaN);
    if(Number.isFinite(date.valueOf()))append(meta,'time',japaneseTime.format(date)).dateTime=date.toISOString();
    else meta.append('日時は未表示');
    if(state.focusId===row.id)heading.focus();
    if(row.read_at)continue;
    const button=append(card,'button','既読にする');
    button.type='button';button.className='soft';button.style.minHeight='44px';
    button.setAttribute('aria-label','既読にする：'+row.title);
    const result=append(card,'p');result.setAttribute('role','status');result.tabIndex=-1;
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
  if(state.rows.length===50)append(root,'p','最新50件を表示しています。');
  if(state.focusId&&!root.contains(root.ownerDocument.activeElement))refresh?.focus();
}
