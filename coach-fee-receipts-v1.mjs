// Scoped reads and atomic coach receipt RPC. A lost response is never retried as a write.
const fields='id,athlete_id,billing_month,course_name,amount,payment_method,payment_status,paid_at';
const methods={bank:'銀行振込',cash:'現金手渡し'};
const labels={unpaid:'未確認',paid:'支払い確認済み',waived:'免除'};
const own=(map,key)=>Object.hasOwn(map,key);
const yen=value=>new Intl.NumberFormat('ja-JP').format(value)+'円';
const nowMonth=()=>{
 const parts=new Intl.DateTimeFormat('en',{timeZone:'Asia/Tokyo',year:'numeric',month:'2-digit'}).formatToParts();
 return parts.find(p=>p.type==='year').value+'-'+parts.find(p=>p.type==='month').value;
};
function el(tag,value){
 const item=document.createElement(tag);
 if(value!==undefined)item.textContent=value;
 return item;
}
function action(label,click){
 const item=el('button',label);item.type='button';item.style.minHeight='44px';item.onclick=click;return item;
}
export function coachFeeReceiptsApi({team,user,request,list,rpc,active}){
 async function verify(){
  const query=new URLSearchParams({select:'role',team_id:'eq.'+team,user_id:'eq.'+user,role:'eq.coach'});
  const rows=await request('/rest/v1/team_members?'+query);
  if(!active()||rows.length!==1||rows[0].role!=='coach')throw Error('Coach unavailable');
 }
 return {
  async list(month){
   await verify();
   const [bills,athletes]=await Promise.all([
    list('monthly_fees',{team_id:'eq.'+team,billing_month:'eq.'+month+'-01',select:fields,order:'id.asc'},active),
    list('athletes',{team_id:'eq.'+team,select:'id,name',order:'id.asc'},active)
   ]);
   await verify();
   const names=new Map(athletes.map(a=>[a.id,a.name]));
   return bills.map(b=>({...b,name:names.get(b.athlete_id)||''}));
  },
  async read(id,month){
   await verify();
   const query=new URLSearchParams({team_id:'eq.'+team,billing_month:'eq.'+month+'-01',id:'eq.'+id,select:fields,limit:'2'});
   const rows=await request('/rest/v1/monthly_fees?'+query);
   await verify();
   return rows.length===1?rows[0]:null;
  },
  async pairs(){
   await verify();
   const config=await rpc('get_sibling_fee_settings_v1',{});
   await verify();
   if(!Array.isArray(config?.pairs))throw Error('Pair settings unavailable');
   return config.pairs;
  },
  async savePair(bills){
   if(!active())throw Error('View closed');
   const entries=bills.map(bill=>({id:bill.id,expected:Object.fromEntries(receiptKeys.map(k=>[k,bill[k]]))}));
   return (await rpc('confirm_sibling_fee_receipts_v1',{p_bills:entries}))===true;
  },
  async save(bill){
   if(!active())throw Error('View closed');
   const expected=Object.fromEntries(receiptKeys.map(k=>[k,bill[k]]));
   return (await rpc('set_fee_receipt_expected_v1',{p_fee_id:bill.id,p_expected:expected}))===true;
  }
 };
}
const receiptKeys=['athlete_id','billing_month','course_name','amount','payment_method','payment_status','paid_at'];
function same(a,b){
 return !!a&&['id',...receiptKeys].every(key=>a[key]===b[key]);
}
const paidDate=value=>{
 if(typeof value!=='string')return '';
 const date=new Date(value);
 return Number.isFinite(date.valueOf())?new Intl.DateTimeFormat('ja-JP',{timeZone:'Asia/Tokyo',dateStyle:'medium',timeStyle:'short'}).format(date):'';
};
export function mountCoachFeeReceipts(root,{active,api,initialMonth=nowMonth()}){
 const select=el('input');select.type='month';select.value=initialMonth;select.setAttribute('aria-label','確認する月謝の月');
 const monthLabel=el('label','何月分を確認しますか？');monthLabel.append(select);
 const search=el('input');search.type='search';search.setAttribute('aria-label','選手名で絞り込み');search.placeholder='例：さくら';
 const searchLabel=el('label','選手名で絞り込み');searchLabel.append(search);
 const filter=el('select');filter.setAttribute('aria-label','支払い状況で絞り込み');
 for(const [key,label] of [['all','すべて'],...Object.entries(labels)])filter.add(new Option(label,key));
 const filterLabel=el('label','支払い状況で絞り込み');filterLabel.append(filter);
 const methodFilter=el('select');methodFilter.setAttribute('aria-label','支払い方法で絞り込み');
 for(const [key,label] of [['all','すべて'],...Object.entries(methods)])methodFilter.add(new Option(label,key));
 const methodLabel=el('label','支払い方法で絞り込み');methodLabel.append(methodFilter);
 const status=el('p');status.setAttribute('role','status');
 const rows=el('div'),decision=el('section');
 let fetched=null,bills=[],pairs=null,selected=null,pending=null,busy=false,visible=40;
 const loadButton=action('月謝を読み込む',load);
 root.append(el('h4','月謝の支払い確認'),el('p','実際に振込や現金を受け取った分だけ確認してください。ここからお金は引き落とされません。'),
  monthLabel,loadButton,status,decision,searchLabel,filterLabel,methodLabel,rows);
 for(const control of [select,search,filter,methodFilter])control.style.minHeight='44px';
 function draw(){
  select.disabled=busy||!!pending;loadButton.disabled=busy||!!pending;
  search.disabled=filter.disabled=methodFilter.disabled=busy||!!pending||!fetched;
  rows.replaceChildren();
  if(!fetched)return;
  const key=search.value.normalize('NFKC').trim().toLowerCase();
  const results=bills.filter(b=>(filter.value==='all'||b.payment_status===filter.value)&&(methodFilter.value==='all'||b.payment_method===methodFilter.value)&&b.name.normalize('NFKC').toLowerCase().includes(key));
  if(!bills.length){rows.append(el('p','この月には発行済みの月謝がありません。'));return;}
  if(!results.length){rows.append(el('p','条件に合う月謝がありません。'));return;}
  rows.append(el('p','表示 '+Math.min(results.length,visible)+' / '+results.length+'件'));
  const totals=el('ul');
  for(const [key,label] of [['unpaid','未確認'],['paid','支払い確認済み'],['waived','免除']]){
   const relevant=results.filter(b=>b.payment_status===key);
   const values=relevant.map(b=>b.amount);
   const total=values.reduce((sum,v)=>sum+v,0);
   const valid=values.every(v=>Number.isSafeInteger(v)&&v>=0)&&Number.isSafeInteger(total);
   if(relevant.length)totals.append(el('li',label+'：'+relevant.length+'人分、'+(valid?yen(total):'金額を確認できません')));
  }
  rows.append(el('h5','絞り込み結果の合計'),totals);
  const shown=results.slice(0,visible),valid=b=>b.name&&b.payment_status==='unpaid'&&b.paid_at===null&&Number.isSafeInteger(b.amount)&&b.amount>0&&own(methods,b.payment_method);
  const eligible=[];
  for(const pair of pairs||[]){
   if(!pair||typeof pair.athlete_a!=='string'||typeof pair.athlete_b!=='string')continue;
   const left=shown.filter(b=>b.athlete_id===pair.athlete_a),right=shown.filter(b=>b.athlete_id===pair.athlete_b);
   if(left.length!==1||right.length!==1)continue;
   const a=left[0],b=right[0];
   if(a.id!==b.id&&a.athlete_id!==b.athlete_id&&valid(a)&&valid(b)&&a.billing_month===b.billing_month&&a.payment_method===b.payment_method&&Number.isSafeInteger(a.amount+b.amount))eligible.push([a,b]);
  }
  if(eligible.length&&typeof api.savePair==='function'){
   const group=el('section');group.append(el('h5','きょうだいのまとめ確認'),el('p','設定済みのきょうだい2人が同じ方法で支払い、両方とも未確認の場合だけまとめられます。'));
   for(const pair of eligible){
    const total=pair.reduce((sum,b)=>sum+b.amount,0),card=el('p');
    card.append(el('strong',pair.map(b=>b.name+' '+yen(b.amount)).join(' ＋ ')),el('br'),el('span','合計 '+yen(total)+' ／ '+methods[pair[0].payment_method]));
    const button=action('2人分をまとめて確認する',()=>choosePair(pair));
    button.setAttribute('aria-label','2人分をまとめて確認する：'+pair.map(b=>b.name).join('・'));
    button.disabled=busy||!!pending;group.append(card,button);
   }
   rows.append(group);
  }
  const list=el('ul');
  for(const b of results.slice(0,visible)){
   const row=el('li'),title=el('strong',b.name||'選手名を確認できません');
   const method=own(methods,b.payment_method)?methods[b.payment_method]:'支払い方法不明';
   const state=own(labels,b.payment_status)?labels[b.payment_status]:'状況不明';
   row.append(title,el('p',b.course_name+' ／ '+yen(b.amount)+' ／ '+method+' ／ '+state));
   if(b.payment_status==='paid'){
    const date=paidDate(b.paid_at);
    if(date)row.append(el('p','確認日時：'+date));
   }
   if(b.name&&Number.isSafeInteger(b.amount)&&b.amount>=0&&own(methods,b.payment_method)&&['paid','unpaid'].includes(b.payment_status)){
    const button=action(b.payment_status==='unpaid'?'入金を確認する':'支払い確認を取り消す',()=>choose(b));
    button.setAttribute('aria-label',button.textContent+'：'+b.name);button.disabled=busy||!!pending;row.append(button);
   }
   list.append(row);
  }
  rows.append(list);
  if(results.length>visible)rows.append(action('さらに表示',()=>{visible+=40;draw();}));
 }
 function clear(){bills=[];pairs=null;fetched=null;selected=null;visible=40;decision.replaceChildren();draw();}
 select.oninput=()=>{clear();status.textContent='月を選んだら「月謝を読み込む」を押してください。';};
 search.oninput=filter.onchange=methodFilter.onchange=()=>{if(selected){selected=null;decision.replaceChildren();status.textContent='絞り込みを変更したため、選択を取り消しました。対象を選び直してください。';}visible=40;draw();};
 async function load(){
  if(!active()||busy||pending)return;
  const month=select.value;
  if(!/^\d{4}-(0[1-9]|1[0-2])$/.test(month)){status.textContent='確認する月を入力してください。';return;}
  busy=true;clear();status.textContent='月謝を読み込んでいます…';
  try{
   const [data,availablePairs]=await Promise.all([api.list(month),typeof api.pairs==='function'?api.pairs().catch(()=>null):null]);
   if(!active())return;
   fetched=month;bills=data;pairs=availablePairs;status.textContent='';
  }catch{
   if(active())status.textContent='月謝を読み込めませんでした。通信とチームの権限を確認し、読み直してください。';
  }finally{busy=false;if(active())draw();}
 }
 function choose(b){
  if(!active()||busy||pending)return;
  selected=b;
  const title=el('h5',b.name+'の月謝（'+fetched.replace('-','年')+'月分）');
  const confirm=action(b.payment_status==='unpaid'?'受け取ったことを記録する':'未確認に戻す',()=>save(b,confirm,back));
  const back=action('やめる',()=>{selected=null;decision.replaceChildren();loadButton.focus();});
  decision.replaceChildren(title,el('p',yen(b.amount)+'・'+methods[b.payment_method]),
   el('p',b.payment_status==='unpaid'?'受け取った金額と方法を確認してください。':'「未確認」に戻ります。実際のお金は返金されません。'),confirm,back);
  title.tabIndex=-1;title.focus();
 }
 async function save(b,confirm,back){
  if(!active()||busy||pending||selected!==b)return;
  const month=fetched;
  busy=true;confirm.disabled=back.disabled=true;draw();
  status.textContent='最新の支払い状況を確かめています…';
  let sent=false;
  try{
   const current=await api.read(b.id,month);
   if(!active())return;
   if(!same(current,b)){
    clear();status.textContent='支払い状況が変わっています。月謝を読み直してください。';return;
   }
   sent=true;
   status.textContent='支払い状況を更新しています…';
   if(!await api.save(b))throw Error('No confirmed update');
   if(!active())return;
   resolved(b.payment_status==='unpaid'?'paid':'unpaid',false,b);
  }catch(error){
   if(!active())return;
   clear();
   if(sent&&error?.code==='PT409'){
    status.textContent='支払い状況が変わっています。今回の変更は行っていません。月謝を読み直してください。';
   }else if(sent&&error?.code==='PGRST202'){
    status.textContent='この環境では新しい支払い確認をまだ利用できません。月謝は変更していません。';
   }else if(sent){
    pending={bill:b,month};
    status.textContent='更新できたか分かりません。もう一度送る前に結果を確認してください。';
    offerCheck();
   }else status.textContent='支払い状況を確認できなかったため変更していません。月謝を読み直してください。';
  }finally{busy=false;if(active())draw();}
 }
 function choosePair(group){
  if(!active()||busy||pending)return;
  selected=group;
  const total=group.reduce((sum,b)=>sum+b.amount,0);
  const title=el('h5','きょうだい2人分の支払い確認（'+fetched.replace('-','年')+'月分）');
  const yes=action('2人分の入金を確認済みにする',()=>savePair(group,yes,back));
  const back=action('やめる',()=>{selected=null;decision.replaceChildren();loadButton.focus();});
  decision.replaceChildren(title,...group.map(b=>el('p',b.name+'：'+yen(b.amount))),el('p','合計 '+yen(total)+'・'+methods[group[0].payment_method]),el('p','実際に受け取った2人分の合計金額を確認してください。'),yes,back);
  title.tabIndex=-1;title.focus();
 }
 async function savePair(group,yes,back){
  if(!active()||busy||pending||selected!==group)return;
  const month=fetched;busy=true;yes.disabled=back.disabled=true;draw();
  let sent=false;
  status.textContent='2人分の最新の支払い状況を確認しています…';
  try{
   const current=await Promise.all(group.map(b=>api.read(b.id,month)));
   if(!active())return;
   if(!current.every((b,i)=>same(b,group[i]))){clear();status.textContent='どちらかの支払い状況が変わっています。2人とも変更していません。月謝を読み直してください。';return;}
   sent=true;status.textContent='2人分をまとめて更新しています…';
   if(!await api.savePair(group))throw Error('No confirmed update');
   if(!active())return;
   clear();status.textContent='2人分の支払いを確認済みにしました。月謝を読み直してください。';
   for(const b of group)status.append(el('p',b.name+'：'+yen(b.amount)+' ／ 支払い確認済み'));
  }catch(error){
   if(!active())return;
   clear();
   if(sent&&['PT409','22023','42501','PGRST202'].includes(error?.code)){
    status.textContent=error.code==='PGRST202'?'この環境ではまとめ確認をまだ利用できません。2人とも変更していません。':'組み合わせや支払い状況が変わっています。2人とも変更していません。月謝を読み直してください。';
   }else if(sent){pending={bills:group,month};status.textContent='2人分の更新結果が分かりません。再送せず、結果を確認してください。';offerPairCheck();}
   else status.textContent='支払い状況を確認できなかったため、2人とも変更していません。月謝を読み直してください。';
  }finally{busy=false;if(active())draw();}
 }
 function offerPairCheck(){
  const check=action('2人分の支払い結果を確認する',async()=>{
   if(!active()||busy||!pending?.bills)return;
   const {bills:group,month}=pending;busy=true;check.disabled=true;
   try{
    const latest=await Promise.all(group.map(b=>api.read(b.id,month)));
    if(!active())return;
    if(!latest.every((row,i)=>row?.id===group[i].id&&row.athlete_id===group[i].athlete_id&&row.billing_month===group[i].billing_month&&own(labels,row.payment_status)))throw Error('Read unconfirmed');
    pending=null;clear();
    status.textContent='現在の2人分の支払い状況です。再送していません。';
    for(const [i,row] of latest.entries())status.append(el('p',group[i].name+'：'+labels[row.payment_status]));
    if(latest[0].payment_status!==latest[1].payment_status)status.append(el('p','確認状況が異なります。実際の入金と照合し、月謝を読み直してください。'));
    else status.append(el('p','続ける場合は月謝を読み直してください。'));
   }catch{if(active())status.textContent='2人分の結果を確認できませんでした。確認ボタンから読み直してください。';}
   finally{busy=false;if(active()){check.disabled=false;draw();(pending?check:loadButton).focus();}}
  });
  decision.replaceChildren(check);
 }
 function resolved(state,observed,bill){
  // The exact confirmation timestamp is not in an RPC response. Reload before any subsequent write.
  clear();
  status.textContent=observed
   ? '現在の表示は「'+labels[state]+'」です。続ける場合は月謝を読み直してください。'
   : (state==='paid'?'支払いを確認済みにしました。':'支払い確認を取り消しました。')+' 続ける場合は月謝を読み直してください。';
  if(bill){
   const [year,month]=bill.billing_month.split('-');
   status.append(el('span','確認した月謝：'+bill.name+'（'+year+'年'+Number(month)+'月分）'));
   status.lastElementChild.style.display='block';
  }
 }
 function offerCheck(){
  const check=action('支払いの結果を確認する',async()=>{
   if(!active()||busy||!pending)return;
   const {bill,month}=pending;
   busy=true;check.disabled=true;
   try{
    const current=await api.read(bill.id,month);
    if(!active())return;
    pending=null;
    if(current?.id===bill.id&&current.athlete_id===bill.athlete_id&&
       current.billing_month===bill.billing_month&&own(labels,current.payment_status)){
     resolved(current.payment_status,true,bill);
    }
    else{clear();status.textContent='月謝の情報を確認できませんでした。月謝を読み直してください。';}
   }catch{
    if(active())status.textContent='結果を読み込めませんでした。確認ボタンで再度読み込めます。';
   }finally{
    busy=false;
    if(active()){
     check.disabled=false;draw();
     (pending?check:loadButton).focus();
    }
   }
  });
  decision.replaceChildren(check);
 }
 void load();
}
