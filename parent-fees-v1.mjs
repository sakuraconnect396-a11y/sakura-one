const MONTH = /^\d{4}-(?:0[1-9]|1[0-2])-01$/;
const DAY = /^\d{4}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])$/;
const yen = new Intl.NumberFormat('ja-JP');
const labelMonth = date => date.slice(0,4) + '年' + Number(date.slice(5,7)) + '月';
const labelDate = date => labelMonth(date) + Number(date.slice(8,10)) + '日';
const methods = new Map([['bank','銀行振込'],['cash','現金手渡し']]);
const statuses = new Map([['paid','受領確認済み'],['waived','免除'],['unpaid','受領確認待ち']]);

export function classifyParentFees(rows,today) {
 if(!Array.isArray(rows)||!DAY.test(today))throw Error('Invalid fee list');
 const thisMonth = today.slice(0,7)+'-01';
 const groups = {current:[],waiting:[],history:[],upcoming:[]};
 for(const row of [...rows].sort((a,b)=>String(b?.billing_month).localeCompare(String(a?.billing_month)))){
  if(!row||typeof row.billing_month!=='string'||!MONTH.test(row.billing_month))throw Error('Invalid billing month');
  const raw = row.amount;
  const amount = typeof raw==='number'||typeof raw==='string'&&/^\d+$/.test(raw) ? Number(raw) : NaN;
  const due = typeof row.due_date==='string'&&DAY.test(row.due_date) ? row.due_date : '';
  const unpaid = row.payment_status==='unpaid';
  const fee = {
   month:row.billing_month, monthLabel:labelMonth(row.billing_month),
   amount:Number.isSafeInteger(amount)&&amount>=0 ? yen.format(amount)+'円' : '金額を確認できません',
   method:methods.get(row.payment_method)||'方法を確認できません',
   deadline:due?labelDate(due):row.due_date==null?'期限なし':'期限を確認できません',
   deadlineDate:due, status:statuses.get(row.payment_status)||'確認状況不明',
   tone:unpaid?'waiting':row.payment_status==='paid'?'paid':'other',
   overdue:unpaid&&!!due&&due<today,
  };
  const group = fee.month===thisMonth ? 'current' : unpaid&&(fee.month<thisMonth||due&&due<=today)
   ? 'waiting' : fee.month>thisMonth ? 'upcoming' : 'history';
  groups[group].push(fee);
 }
 return groups;
}

function el(parent,tag,value,cls){
 const node = parent.ownerDocument.createElement(tag);
 if(value)node.textContent=value;
 if(cls)node.className=cls;
 parent.append(node);
 return node;
}

export function renderParentFeeStatus(root,state,{refresh,restoreFocus=false}={}) {
 root.replaceChildren();
 root.className='parent-fees-v1';
 if(state.kind==='loading'){
  el(root,'p','月謝を読み込んでいます…').setAttribute('role','status');
  return;
 }
 if(state.kind==='error'){
  el(root,'p','月謝を読み込めませんでした。通信を確認して再読み込みしてください。').setAttribute('role','status');
  el(root,'button','月謝を再読み込み','soft').type='button';
  root.lastElementChild.onclick=refresh;
  if(restoreFocus)root.lastElementChild.focus();
  return;
 }
 const {current,waiting,history,upcoming}=classifyParentFees(state.rows,state.today);
 const notice=el(root,'p',state.rows.length
   ? 'お支払い後、コーチが確認するまで「受領確認待ち」と表示されます。この画面での決済はできません。'
   : '表示できる月謝の記録はありません。請求が発行されるとここに表示されます。','fee-guide-v1');
 if(!state.rows.length)notice.setAttribute('role','status');
 const button=el(root,'button','最新の確認状況を読み込む','soft');button.type='button';button.onclick=refresh;
 if(restoreFocus)button.focus();
 if(!state.rows.length)return;
 function card(panel,fee){
  const article=el(panel,'article',null,'fee-card-v1');
  article.dataset.feeMonth=fee.month;
  const head=el(article,'div',null,'fee-card-head-v1');
  el(head,'h4',fee.monthLabel);
  el(head,'span',fee.status,'fee-state-v1').dataset.tone=fee.tone;
  el(article,'strong',fee.amount,'fee-amount-v1');
  const dl=el(article,'dl');
  el(dl,'dt','支払い方法');el(dl,'dd',fee.method);
  el(dl,'dt','支払期限');
  const due=el(dl,'dd');
  if(fee.deadlineDate)el(due,'time',fee.deadline).dateTime=fee.deadlineDate;
  else due.textContent=fee.deadline;
  if(fee.overdue)el(article,'p','支払期限を過ぎています。お支払い済みの場合は、コーチの確認をお待ちください。','fee-overdue-v1');
 }
 el(root,'h3','今月の月謝');
 if(current.length)for(const fee of current)card(root,fee);
 else el(root,'p','今月分の請求はまだ表示されていません。');
 if(waiting.length){
  el(root,'h3','今月分以外の受領確認待ち');
  for(const fee of waiting)card(root,fee);
 }
 for(const [name,entries] of [['来月以降の請求',upcoming],['過去の確認済み・免除など',history]]){
  if(!entries.length)continue;
  const detail=el(root,'details',null,'fee-history-v1');el(detail,'summary',name+'（'+entries.length+'件）');
  for(const fee of entries)card(detail,fee);
 }
 if(state.rows.length===24)el(root,'p','最新24件の請求を表示しています。','fee-guide-v1');
}
