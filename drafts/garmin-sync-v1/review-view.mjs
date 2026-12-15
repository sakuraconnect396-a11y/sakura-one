const list=document.querySelector('#candidates');
const status=document.querySelector('#status');
const refresh=document.querySelector('#refresh');
const km=new Intl.NumberFormat('ja-JP',{maximumFractionDigits:3});
let busy=false;

function setBusy(value){
  busy=value;
  refresh.disabled=value;
  for(const button of list.querySelectorAll('button'))button.disabled=value||button.dataset.saving==='true';
}
function rowFor(candidate){
  const row=document.createElement('li');
  const title=document.createElement('h2');
  title.textContent=candidate.date;
  const metrics=document.createElement('p');
  const distance=candidate.distanceKm===null?'距離なし':km.format(candidate.distanceKm)+' km';
  const duration=candidate.durationMinutes===0?'1分未満（分単位では0分）':candidate.durationMinutes+'分';
  metrics.textContent=distance+' ／ '+duration;
  const save=document.createElement('button');
  save.type='button';
  save.textContent=candidate.state==='similar'?'別の練習として保存':candidate.state==='retry'?'保存を再試行':candidate.state==='saving'?'保存中…':'日誌に保存';
  save.dataset.saving=String(candidate.state==='saving');
  save.dataset.candidateId=candidate.candidateId;
  save.disabled=candidate.state==='saving';
  save.addEventListener('click',()=>void confirm(candidate,save));
  row.append(title,metrics);
  if(candidate.state==='similar'){
    const warning=document.createElement('p');
    warning.textContent='同じ日に距離・時間が近い日誌があります。同じ練習なら保存しないでください。';
    const dismiss=document.createElement('button');
    dismiss.type='button';
    dismiss.textContent='同じ練習なので候補から外す';
    dismiss.addEventListener('click',()=>void dismissSimilar(candidate));
    row.append(warning,dismiss);
  }
  row.append(save);
  return row;
}

async function load(note=''){
  list.replaceChildren();
  const result=await fetch('/candidates',{cache:'no-store'});
  if(!result.ok)throw new Error('Unavailable');
  const {linked,items}=await result.json();
  if(!linked){
    status.textContent='ガーミンとの連携が解除されています。';
    return;
  }
  list.replaceChildren(...items.map(rowFor));
  status.textContent=note||(!items.length?'新しい記録候補はありません。':items.length+'件の記録候補があります。');
}

async function update(){
  if(busy)return;
  setBusy(true);
  status.textContent='候補を確認中…';
  try{await load();}
  catch{status.textContent='候補を確認できません。通信が戻ったら「候補を更新」を押してください。';}
  finally{setBusy(false);}
}

async function confirm(candidate,previousButton){
  if(busy)return;
  setBusy(true);
  status.textContent='保存を確認中…';
  try{
    const reply=await fetch('/confirm/'+candidate.candidateId+(candidate.state==='similar'?'/separate':''),{method:'POST',cache:'no-store'});
    if(!reply.ok)throw new Error('Unavailable');
    const {outcome}=await reply.json();
    const message=outcome==='saved'?'日誌に保存しました。'
      :outcome==='already-saved'?'日誌に保存済みです。'
      :outcome==='similar'?'似た日誌が見つかりました。まだ保存していません。'
      :outcome==='retry'?'保存を確認できません。「保存を再試行」を押してください。'
      :outcome==='saving'?'保存中です。時間をおいて候補を更新してください。'
      :'この候補は利用できなくなりました。';
    await load(message);
    setBusy(false);
    const retry=[...list.querySelectorAll('button')].find(button=>button.dataset.candidateId===candidate.candidateId);
    ((outcome==='retry'||outcome==='similar')&&retry?retry:refresh).focus();
  }catch{
    // If the save reply was lost, checking again uses the same candidate ID.
    if(previousButton.isConnected)previousButton.textContent='保存を再試行';
    status.textContent='保存結果を確認できません。再試行するか、候補を更新してください。';
  }finally{setBusy(false);}
}
async function dismissSimilar(candidate){
  if(busy)return;
  setBusy(true);
  status.textContent='候補を確認中…';
  try{
    const reply=await fetch('/dismiss/'+candidate.candidateId,{method:'POST',cache:'no-store'});
    if(!reply.ok)throw new Error('Unavailable');
    const {outcome}=await reply.json();
    await load(outcome==='dismissed'?'候補から外しました。既存の日誌は変更していません。':'この候補は利用できなくなりました。');
  }catch{
    status.textContent='確認できません。再試行するか、候補を更新してください。';
  }finally{
    setBusy(false);
    refresh.focus();
  }
}
refresh.addEventListener('click',()=>void update());
await update();
