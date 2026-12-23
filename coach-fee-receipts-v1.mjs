// Existing scoped reads and coach RPCs only. A lost response is never retried as a write.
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
  async save(bill){
   if(!active())throw Error('View closed');
   return bill.payment_status==='unpaid'
    ? (await rpc('confirm_monthly_fees',{p_fee_ids:[bill.id]}))===1
    : (await rpc('cancel_fee_confirmation',{p_fee_id:bill.id}))===true;
  }
 };
}
function same(a,b){
 return !!a&&['id','athlete_id','billing_month','amount','payment_method','payment_status','paid_at'].every(key=>a[key]===b[key]);
}
export function mountCoachFeeReceipts(root,{active,api,initialMonth=nowMonth()}){
 const select=el('input');select.type='month';select.value=initialMonth;select.setAttribute('aria-label','確認する月謝の月');
 const monthLabel=el('label','何月分を確認しますか？');monthLabel.append(select);
 const search=el('input');search.type='search';search.setAttribute('aria-label','選手名で絞り込み');search.placeholder='例：さくら';
 const searchLabel=el('label','選手名で絞り込み');searchLabel.append(search);
 const filter=el('select');filter.setAttribute('aria-label','支払い状況で絞り込み');
 for(const [key,label] of [['all','すべて'],...Object.entries(labels)])filter.add(new Option(label,key));
 const filterLabel=el('label','支払い状況で絞り込み');filterLabel.append(filter);
 const status=el('p');status.setAttribute('role','status');
 const rows=el('div'),decision=el('section');
 let fetched=null,bills=[],selected=null,pending=null,busy=false,visible=40;
 const loadButton=action('月謝を読み込む',load);
 root.append(el('h4','月謝の支払い確認'),el('p','実際に振込や現金を受け取った分だけ確認してください。ここからお金は引き落とされません。'),
  monthLabel,loadButton,status,decision,searchLabel,filterLabel,rows);
 for(const control of [select,search,filter])control.style.minHeight='44px';
 function draw(){
  select.disabled=busy||!!pending;loadButton.disabled=busy||!!pending;
  search.disabled=filter.disabled=busy||!!pending||!fetched;
  rows.replaceChildren();
  if(!fetched)return;
  const key=search.value.normalize('NFKC').trim().toLowerCase();
  const results=bills.filter(b=>(filter.value==='all'||b.payment_status===filter.value)&&b.name.normalize('NFKC').toLowerCase().includes(key));
  if(!bills.length){rows.append(el('p','この月には発行済みの月謝がありません。'));return;}
  if(!results.length){rows.append(el('p','条件に合う月謝がありません。'));return;}
  rows.append(el('p','表示 '+Math.min(results.length,visible)+' / '+results.length+'件'));
  const list=el('ul');
  for(const b of results.slice(0,visible)){
   const row=el('li'),title=el('strong',b.name||'選手名を確認できません');
   const method=own(methods,b.payment_method)?methods[b.payment_method]:'支払い方法不明';
   const state=own(labels,b.payment_status)?labels[b.payment_status]:'状況不明';
   row.append(title,el('p',b.course_name+' ／ '+yen(b.amount)+' ／ '+method+' ／ '+state));
   if(b.name&&Number.isSafeInteger(b.amount)&&b.amount>=0&&own(methods,b.payment_method)&&['paid','unpaid'].includes(b.payment_status)){
    const button=action(b.payment_status==='unpaid'?'入金を確認する':'支払い確認を取り消す',()=>choose(b));
    button.setAttribute('aria-label',button.textContent+'：'+b.name);button.disabled=busy||!!pending;row.append(button);
   }
   list.append(row);
  }
  rows.append(list);
  if(results.length>visible)rows.append(action('さらに表示',()=>{visible+=40;draw();}));
 }
 function clear(){bills=[];fetched=null;selected=null;visible=40;decision.replaceChildren();draw();}
 select.oninput=()=>{clear();status.textContent='月を選んだら「月謝を読み込む」を押してください。';};
 search.oninput=filter.onchange=()=>{visible=40;draw();};
 async function load(){
  if(!active()||busy||pending)return;
  const month=select.value;
  if(!/^\d{4}-(0[1-9]|1[0-2])$/.test(month)){status.textContent='確認する月を入力してください。';return;}
  busy=true;clear();status.textContent='月謝を読み込んでいます…';
  try{
   const data=await api.list(month);
   if(!active())return;
   fetched=month;bills=data;status.textContent='';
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
  confirm.focus();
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
   resolved(b.payment_status==='unpaid'?'paid':'unpaid',false);
  }catch{
   if(!active())return;
   clear();
   if(sent){
    pending={bill:b,month};
    status.textContent='更新できたか分かりません。もう一度送る前に結果を確認してください。';
    offerCheck();
   }else status.textContent='支払い状況を確認できなかったため変更していません。月謝を読み直してください。';
  }finally{busy=false;if(active())draw();}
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
