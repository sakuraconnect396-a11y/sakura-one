// A self-contained demonstration of the attendance workflow. No network or browser storage.
const labels=Object.freeze({attending:'参加予定',absent:'欠席',undecided:'未定'});
const actors=Object.freeze({athlete:'選手本人',parent:'保護者'});
const months={'2026-12':'12月の練習','2026-11':'11月の練習'};
const when=new Intl.DateTimeFormat('ja-JP',{timeZone:'Asia/Tokyo',dateStyle:'medium',timeStyle:'short'});
const initial=()=>({status:'attending',reason:'',version:0});
const fmt=(timestamp)=>when.format(new Date(timestamp));

function node(tag,text){
 const element=document.createElement(tag);
 if(text!==undefined)element.textContent=text;
 return element;
}
function button(text,type='button'){
 const control=node('button',text);
 control.type=type;
 return control;
}

export function createAttendanceDemo(panel){
 let current,history,drafts,role,month;
 function reset(){
  current=initial();history=[];drafts=new Map();month='2026-12';
 }
 function coach(){
  const label=node('label','対象月'),select=node('select');
  for(const [value,title] of Object.entries(months))select.add(new Option(title,value));
  select.value=month;
  select.onchange=()=>{month=select.value;render('coach');panel.querySelector('select').focus();};
  label.append(select);
  const latest=month==='2026-12'?current:{status:'absent',reason:'学校行事'};
  const rows=month==='2026-12'?[...history].reverse():[
   {actor:'athlete',from:'attending',to:'absent',reason:'学校行事',at:Date.UTC(2026,10,21,5,4)},
  ];
  const heading=node('p','選手A ／ '+labels[latest.status]+(latest.reason?' ／ '+latest.reason:''));
  const details=node('details'),list=node('ol');
  details.append(node('summary','変更履歴'));
  for(const row of rows){
   list.append(node('li',[fmt(row.at),actors[row.actor],labels[row.from]+' → '+labels[row.to],row.reason].filter(Boolean).join(' ／ ')));
  }
  details.append(rows.length?list:node('p','まだ変更履歴はありません。'));
  const schedule=node('p','対象月に開催日が重なる予定も表示します。');
  const camp=node('p','11/30〜12/1 ／ 月をまたぐ架空の合宿');
  const detailExample=node('details');
  detailExample.append(node('summary','大人数の出欠詳細の表示例'),
   node('p','開催期間：11/30〜12/1'),
   node('p','参加予定1000名 ／ 欠席1名 ／ 未定0名'),
   node('p','1,001人目の回答まで取得する例です。人数と選手は架空です。'));
  const candidates=node('div'),candidateRetry=button('追加候補を再取得（デモ）');
  candidates.append(node('p','追加候補を取得できませんでした。上の出欠は確認できます。'),candidateRetry);
  detailExample.append(candidates);
  candidateRetry.onclick=()=>{
   const label=node('label','追加する選手を氏名で検索（デモ）'),search=node('input'),count=node('p');
   search.type='search';label.append(search);count.setAttribute('role','status');
   const entries=['架空選手A','架空選手B'].map(name=>{
    const row=node('label'),cb=node('input');cb.type='checkbox';row.append(cb,document.createTextNode(name));
    return {row,name,cb};
   });
   const update=()=>{
    for(const entry of entries)entry.row.hidden=!entry.name.toLowerCase().includes(search.value.trim().toLowerCase());
    count.textContent='表示 '+entries.filter(x=>!x.row.hidden).length+'名 ／ 選択 '+entries.filter(x=>x.cb.checked).length+'名';
   };
   search.oninput=update;for(const entry of entries)entry.cb.onchange=update;
   const simulate=button('通信が途切れた場合を試す（デモ）'),notice=node('p');
   notice.setAttribute('role','status');
   simulate.onclick=()=>{
    const selected=entries.filter(x=>x.cb.checked);
    if(!selected.length){notice.textContent='選手を選択してから試してください。';return;}
    simulate.disabled=true;search.disabled=true;for(const entry of entries)entry.cb.disabled=true;
    notice.textContent='通信が途切れた可能性があります。再送せず、最新の登録状況を確認してください。';
    const verify=button('登録状況を確認する（デモ）');
    verify.onclick=()=>{
     notice.textContent='選択した '+selected.length+'名の登録を確認しました。このデモでは保存しません。';
     verify.remove();notice.tabIndex=-1;notice.focus();
    };
    candidates.append(verify);verify.focus();
   };
   candidates.replaceChildren(label,count,...entries.map(x=>x.row),simulate,notice);update();search.focus();
  };
  const registration=button('選手登録を開く');
  const sample=node('details');
  const sampleStatus=node('p','このデモでは実際に保存しません。'),disconnect=button('選手登録後の通信切断を試す（デモ）'),verifyAthlete=button('選手の登録状況を確認する（デモ）');
  sampleStatus.setAttribute('role','status');verifyAthlete.hidden=true;
  disconnect.onclick=()=>{
   disconnect.disabled=true;verifyAthlete.hidden=false;
   sampleStatus.textContent='登録結果が確認できません。新しく登録する前に、今回の登録状況を確認してください。';
   verifyAthlete.focus();
  };
  verifyAthlete.onclick=()=>{
   verifyAthlete.hidden=true;disconnect.disabled=false;
   sampleStatus.textContent='架空選手Aの登録を確認しました。選手一覧には1人だけ表示されます。';
   sampleStatus.tabIndex=-1;sampleStatus.focus();
  };
  sample.append(node('summary','選手登録の画面例'),node('p','氏名・競技区分・学年を入力します。'),disconnect,verifyAthlete,sampleStatus);
  sample.hidden=true;
  registration.onclick=()=>{sample.hidden=false;sample.open=true;sample.querySelector('summary').focus();};
  const home=node('details'), location=node('select'), totals=node('div');
  location.setAttribute('aria-label','本日の出欠の拠点（デモ）');
  for(const name of ['全拠点','横浜','世田谷'])location.add(new Option(name,name));
  const events=[
   ['横浜','月をまたぐ架空の合宿 ／ 11/30〜12/1','参加予定2名 ／ 欠席1名 ／ 未定0名'],
   ['世田谷','架空の通常練習 ／ 12/1','参加予定3名 ／ 欠席0名 ／ 未定1名'],
  ];
  function draw(){totals.replaceChildren();for(const [venue,title,count] of events){
   if(location.value==='全拠点'||location.value===venue)totals.append(node('p',venue+' ／ '+title+' ／ '+count));
  }}
  location.onchange=draw;draw();
  home.append(node('summary','本日の出欠状況の表示例'),node('p','12/1（日本時間）'),location,totals);
  const menus=node('div'), retry=button('練習メニューを再取得（デモ）');
  menus.setAttribute('role','status');
  menus.append(node('p','通信エラーの例：練習メニューだけ取得できませんでした。'),retry);
  retry.onclick=()=>{menus.replaceChildren(node('p','架空の練習メニュー：ジョグ30分'));};
  home.append(menus);
  panel.append(home,label,schedule,camp,detailExample,heading,details,registration,sample);
 }
 function respond(){
  const capturedRole=role;
  const draft=drafts.get(role)||{...current};
  drafts.set(role,draft);
  const example=node('details');
  example.append(node('summary','開催中の合宿の表示例'),
   node('p','11/30〜12/1 ／ 月をまたぐ架空の合宿。12/1も回答一覧に表示されます。'));
  panel.append(example,node('p','12月の練習 ／ 選手A'));
  if(draft.saved)panel.append(node('p','回答を保存しました。'));
  const form=node('form'),statusLabel=node('label','練習の出欠'),select=node('select');
  for(const [value,title] of Object.entries(labels))select.add(new Option(title,value));
  select.value=draft.status;
  statusLabel.append(select);
  const reasonLabel=node('label','欠席理由（任意）'),reason=node('textarea');
  reason.value=draft.reason;
  reason.maxLength=160;
  reasonLabel.append(reason);
  const save=button('回答を保存','submit'),review=button('最新の回答を確認する'),restore=button('送信前の入力に戻す'),notice=node('p','');
  notice.setAttribute('role','status');
  const update=()=>{
   reasonLabel.hidden=select.value!=='absent';
   if(draft.version===current.version){
    review.hidden=true;save.disabled=false;
   }else if(draft.conflict){
    notice.textContent='別の立場から回答が更新されました。入力は残しています。上書きする前に、最新の回答を確認してください。';
    review.hidden=false;save.disabled=true;
   }
  };
  review.hidden=true;restore.hidden=true;
  select.onchange=()=>{draft.status=select.value;draft.saved=false;update();};
  reason.oninput=()=>{draft.reason=reason.value;draft.saved=false;};
  let previousInput=null;
  review.onclick=()=>{
   previousInput={status:draft.status,reason:draft.reason};
   draft.version=current.version;draft.conflict=false;
   draft.status=select.value=current.status;draft.reason=reason.value=current.reason;
   notice.textContent='最新の回答：'+labels[current.status]+(current.reason?' ／ '+current.reason:'')+'。必要であれば送信前の入力に戻せます。';
   restore.hidden=false;
   update();
   restore.focus();
  };
  restore.onclick=()=>{
   if(!previousInput||draft.version!==current.version)return;
   draft.status=select.value=previousInput.status;draft.reason=reason.value=previousInput.reason;
   previousInput=null;restore.hidden=true;
   notice.textContent='送信前の入力に戻しました。まだ保存されていません。';
   update();
   select.focus();
  };
  form.onsubmit=(event)=>{
   event.preventDefault();
   if(capturedRole!==role||!form.isConnected)return;
   if(draft.version!==current.version){draft.conflict=true;restore.hidden=true;update();return;}
   const nextReason=select.value==='absent'?reason.value.trim():'';
   if(select.value!==current.status||nextReason!==current.reason){
    history.push({actor:role,from:current.status,to:select.value,reason:nextReason,at:Date.UTC(2026,11,16,10,30+history.length)});
    current={status:select.value,reason:nextReason,version:current.version+1};
   }
   drafts.set(role,{...current,saved:true});
   render(role);
  };
  form.append(statusLabel,reasonLabel,save,review,restore,notice);
  panel.append(form);
  update();
 }
 function render(nextRole){
  role=nextRole;panel.replaceChildren();
  if(role==='coach')coach();
  else if(Object.hasOwn(actors,role))respond();
 }
 reset();
 return {reset,render};
}
