export function parentMakeupDateLabel(row,fallback){
  if(!row)return fallback;
  const date=/^(\d{4})-(\d{2})-(\d{2})$/.exec(row.event_date||'');
  return [date?date[1]+'年'+Number(date[2])+'月'+Number(date[3])+'日':row.event_date,row.title,row.location].filter(Boolean).join(' ／ ');
}

export function parentMakeupButton(label,action){
  const button=document.createElement('button');
  button.type='button';button.className='soft';
  button.textContent=label;button.style.minHeight='44px';
  button.onclick=action;
  return button;
}

export function renderParentMakeupHistory(root,history,events){
  const title=document.createElement('h3');title.textContent='振替の申請履歴';root.append(title);
  const note=document.createElement('p');
  note.textContent=history.length>100?'新しい申請から100件を表示しています。':
    history.length===0?'まだ振替の申請はありません。':'コーチの確認結果はここに表示されます。';
  root.append(note);
  for(const entry of history.slice(0,100)){
    const article=document.createElement('article');article.className='card';
    article.style.overflowWrap='anywhere';
    const state=document.createElement('strong');
    state.textContent=({pending:'コーチの確認待ち',approved:'振替が決まりました',rejected:'振替は認められませんでした'})[entry.status]||'申請状況を確認できません';
    article.append(state);
    for(const [prefix,id,fallback] of [
      ['欠席した練習：',entry.source_event_id,'情報を表示できません'],
      ['振替先：',entry.target_event_id,'情報を表示できません']
    ]){
      const p=document.createElement('p');p.textContent=prefix+parentMakeupDateLabel(events.get(id),fallback);article.append(p);
    }
    root.append(article);
  }
}

export function parentMakeupResult(history,selection){
  if(!selection)return '';
  return history.some(row=>row.source_event_id===selection.source&&row.target_event_id===selection.target&&
    (selection.id?row.id===selection.id:!selection.previousIds?.has(row.id)))
    ?'振替の申請を確認できました。下の履歴で結果を確認できます。'
    :'履歴に振替の申請が見つかりません。送信できたか不明なときは、再申請の前にコーチへご確認ください。';
}
