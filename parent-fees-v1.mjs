const MONTH = /^\d{4}-(?:0[1-9]|1[0-2])-01$/;
const DAY = /^\d{4}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])$/;
const yen = new Intl.NumberFormat('ja-JP');
const formatYen = value => yen.format(value)+'円';
const amountOf = raw => typeof raw==='number'||typeof raw==='string'&&/^\d+$/.test(raw) ? Number(raw) : NaN;
const validYen = value => Number.isSafeInteger(value)&&value>=0;
const calendarDay = value => {
 if(typeof value!=='string'||!DAY.test(value))return false;
 const [year,month,day]=value.split('-').map(Number);
 const leap=year%4===0&&(year%100!==0||year%400===0);
 return year>0&&day<=[31,leap?29:28,31,30,31,30,31,31,30,31,30,31][month-1];
};
const commonColumns = 'billing_month,amount,payment_method,due_date,payment_status';

export async function readParentFees(request,{team,athleteId,active}){
 const read = select => request('/rest/v1/monthly_fees?'+new URLSearchParams({
  team_id:'eq.'+team,athlete_id:'eq.'+athleteId,select,order:'billing_month.desc',limit:'24'
 }));
 // Unmigrated databases continue to serve the original list. Never retry access or network failures.
 try{return await read(commonColumns+',base_amount,discount_amount,sibling_discount_amount');}
 catch(error){
  if(!error?.missingSiblingDiscountColumn||error.isAccessError||!active())throw error;
  return read(commonColumns);
 }
}
const labelMonth = date => date.slice(0,4) + '年' + Number(date.slice(5,7)) + '月';
const labelDate = date => labelMonth(date) + Number(date.slice(8,10)) + '日';
const methods = new Map([['bank','銀行振込'],['cash','現金手渡し']]);
const statuses = new Map([['paid','支払い確認済み'],['waived','支払い不要（免除）'],['unpaid','コーチの支払い確認はまだです']]);

export function classifyParentFees(rows,today) {
 if(!Array.isArray(rows)||!calendarDay(today))throw Error('Invalid fee list');
 const thisMonth = today.slice(0,7)+'-01';
 const groups = {current:[],waiting:[],history:[],upcoming:[]};
 for(const row of [...rows].sort((a,b)=>String(b?.billing_month).localeCompare(String(a?.billing_month)))){
  if(!row||typeof row.billing_month!=='string'||!MONTH.test(row.billing_month))throw Error('Invalid billing month');
  const amount = amountOf(row.amount);
  const base = amountOf(row.base_amount), totalDiscount = amountOf(row.discount_amount);
  const sibling = amountOf(row.sibling_discount_amount);
  // A discount is labeled as sibling-only when the snapshot explicitly says so and reconciles.
  const breakdown = [amount,base,totalDiscount,sibling].every(validYen)&&
   totalDiscount>0&&sibling<=totalDiscount&&base-totalDiscount===amount
   ? {base:formatYen(base),sibling:sibling>0?'−'+formatYen(sibling):null,
      other:totalDiscount>sibling?'−'+formatYen(totalDiscount-sibling):null} : null;
  const due = calendarDay(row.due_date) ? row.due_date : '';
  const unpaid = row.payment_status==='unpaid';
  const fee = {
   month:row.billing_month, monthLabel:labelMonth(row.billing_month),
   isFutureMonth:row.billing_month>thisMonth,
   showWaivedAmountLabel:row.payment_status==='waived'&&validYen(amount)&&amount>0,
   amount:validYen(amount) ? formatYen(amount) : '金額を確認できません',breakdown,
   method:methods.get(row.payment_method)||'方法を確認できません',
   deadline:due?labelDate(due):row.due_date===null?'期限なし':'期限を確認できません',
   deadlineDate:due, status:statuses.get(row.payment_status)||'確認状況不明',
   tone:unpaid?'waiting':row.payment_status==='paid'?'paid':'other',
   guidance:unpaid&&methods.has(row.payment_method)&&Number.isSafeInteger(amount)&&amount>0&&
    (due||row.due_date===null) ? 'pay' : 'check',
  };
  // A future billing month can have a due date this month. Show it before that date passes.
  const dueByThisMonth = due!==''&&due.slice(0,7)<=today.slice(0,7);
  const group = fee.month===thisMonth ? 'current' : unpaid&&(fee.month<thisMonth||dueByThisMonth)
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

export function renderParentFeeStatus(root,state,{refresh,restoreFocus=false,expandedGroups=[]}={}) {
 root.replaceChildren();
 root.className='parent-fees-v1';
 if(state.kind==='loading'){
  el(root,'p','月謝を読み込んでいます…').setAttribute('role','status');
  return;
 }
 if(state.kind==='error'){
  el(root,'p','月謝を読み込めませんでした。通信を確認して「もう一度読み込む」を押してください。').setAttribute('role','status');
  el(root,'button','もう一度読み込む','soft').type='button';
  root.lastElementChild.onclick=refresh;
  if(restoreFocus)root.lastElementChild.focus();
  return;
 }
 const {current,waiting,history,upcoming}=classifyParentFees(state.rows,state.today);
 const notice=el(root,'p',state.rows.length
   ? 'この画面では月謝の状況を確認できます。アプリ内で支払うことはできません。'
   : '表示できる月謝はありません。月謝が見つからないときはコーチにご確認ください。','fee-guide-v1');
 notice.dataset.feeReadyV1='';
 if(!state.rows.length)notice.setAttribute('role','status');
 const button=el(root,'button','月謝の状況を更新','soft');button.type='button';button.onclick=refresh;
 if(restoreFocus){
  button.focus();
  if(state.rows.length)el(root,'p','月謝の表示を更新しました。','fee-guide-v1').setAttribute('role','status');
 }
 if(!state.rows.length)return;
 function card(panel,fee){
  const article=el(panel,'article',null,'fee-card-v1');
  article.dataset.feeMonth=fee.month;
  const head=el(article,'div',null,'fee-card-head-v1');
  el(head,'h4',fee.monthLabel);
  el(head,'span',fee.status,'fee-state-v1').dataset.tone=fee.tone;
  const amountLine=el(article,'strong',null,'fee-amount-v1');
  if(fee.showWaivedAmountLabel)amountLine.append('免除になった月謝：');
  el(amountLine,'span',fee.amount);
  const dl=el(article,'dl');
  if(fee.breakdown){
   const {base,sibling,other}=fee.breakdown;
   el(dl,'dt','割引前の月謝');el(dl,'dd',base);
   if(sibling){el(dl,'dt','兄弟割');el(dl,'dd',sibling);}
   if(other){el(dl,'dt',sibling?'その他の割引':'割引');el(dl,'dd',other);}
  }
  el(dl,'dt','支払い方法');el(dl,'dd',fee.method);
  el(dl,'dt','支払い期限');
  const due=el(dl,'dd');
  if(fee.deadlineDate)el(due,'time',fee.deadline).dateTime=fee.deadlineDate;
  else due.textContent=fee.deadline;
  if(fee.tone==='waiting'){
   const alreadyPaid=el(article,'p',null,'fee-guide-v1');
   el(alreadyPaid,'strong','すでに支払った方：');
   alreadyPaid.append('払い直さず、コーチの確認をお待ちください。');
   const notPaid=el(article,'p',null,'fee-guide-v1');
   el(notPaid,'strong','まだ支払っていない方：');
   notPaid.append(fee.guidance!=='pay'
     ? '支払う前に、コーチにご確認ください。'
     : fee.isFutureMonth
       ? '今月分とは別の請求です。いつ支払うかは、期限とチームの案内をご確認ください。'
       : '金額と期限を確認し、表示の方法でお支払いください。');
  }
 }
 el(root,'h3','今月の月謝');
 if(current.length)for(const fee of current)card(root,fee);
 else el(root,'p','今月分の月謝はまだ表示されていません。');
 if(waiting.length){
  el(root,'h3','ほかの月で支払い確認が済んでいない分');
  for(const fee of waiting)card(root,fee);
 }
 for(const [key,name,entries] of [['upcoming','来月以降の請求',upcoming],['history','過去の月謝',history]]){
  if(!entries.length)continue;
  const detail=el(root,'details',null,'fee-history-v1');detail.dataset.feeGroup=key;detail.open=expandedGroups.includes(key);
  el(detail,'summary',name+'（'+entries.length+'件）');
  for(const fee of entries)card(detail,fee);
 }
 if(state.rows.length===24)el(root,'p','新しい月謝を24件まで表示しています。','fee-guide-v1');
}
