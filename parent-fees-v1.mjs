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
 try{return await read(commonColumns+',course_name,base_amount,discount_amount,sibling_discount_amount');}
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
 const groups = {current:[],waiting:[],history:[],upcoming:[]},seenMonths=new Set();
 for(const row of [...rows].sort((a,b)=>String(b?.billing_month).localeCompare(String(a?.billing_month)))){
  if(!row||typeof row.billing_month!=='string'||!MONTH.test(row.billing_month)||seenMonths.has(row.billing_month))throw Error('Invalid or duplicate billing month');
  seenMonths.add(row.billing_month);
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
   course:typeof row.course_name==='string'&&row.course_name.trim()?row.course_name:'',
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

// Only the exact current month for server-authorized linked children of
// one team. Never derive a charge from editable course settings or assume
// a missing/waived invoice is an unpaid bill.
const scopeId = id => typeof id==='string'&&/^[a-zA-Z0-9-]{1,80}$/.test(id);
function familyScope(children,team,today){
 if(!scopeId(team)||!calendarDay(today)||!Array.isArray(children)||children.length<2||children.length>50||
    children.some(c=>!c||!scopeId(c.id)||typeof c.name!=='string'||!c.name.trim())||
    new Set(children.map(c=>c.id)).size!==children.length)throw Error('Invalid family scope');
 return today.slice(0,7)+'-01';
}
export async function readFamilyFees(request,{team,children,today,active}){
 const month=familyScope(children,team,today);
 if(!active())throw Error('Inactive family scope');
 return request('/rest/v1/monthly_fees?'+new URLSearchParams({
  team_id:'eq.'+team,athlete_id:'in.('+children.map(c=>c.id).join(',')+')',
  billing_month:'eq.'+month,select:'team_id,athlete_id,billing_month,course_name,amount,payment_status,base_amount,discount_amount,sibling_discount_amount',
  order:'athlete_id.asc',limit:String(children.length+1)
 }));
}
export function classifyFamilyFees(rows,{team,children,today,selectedId,selectedRows}){
 const month=familyScope(children,team,today),names=new Map(children.map(c=>[c.id,c.name]));
 if(!Array.isArray(rows)||rows.length>children.length||!Array.isArray(selectedRows)||!names.has(selectedId))throw Error('Invalid family invoice list');
 const seen=new Set();let valid=true,discountKnown=true,total=0,paid=0,waiting=0,sibling=0,other=0;
 const selected=selectedRows.filter(r=>r?.billing_month===month);
 const summary=rows.map(row=>{
  if(!row||row.team_id!==team||row.billing_month!==month||!names.has(row.athlete_id)||seen.has(row.athlete_id))throw Error('Family invoice scope mismatch');
  seen.add(row.athlete_id);
  const amount=amountOf(row.amount),status=row.payment_status,validStatus=statuses.has(status);
  const good=validYen(amount)&&validStatus;
  if(!good)valid=false;
  if(good&&status!=='waived'){
   total+=amount;if(status==='paid')paid+=amount;else waiting+=amount;
   const b=amountOf(row.base_amount),d=amountOf(row.discount_amount),s=amountOf(row.sibling_discount_amount);
   if([b,d,s].every(validYen)&&s<=d&&b-d===amount){sibling+=s;other+=d-s;}else discountKnown=false;
  }
  return {name:names.get(row.athlete_id),course:typeof row.course_name==='string'?row.course_name:'',
   amount:good?formatYen(amount):'金額を確認できません',status:validStatus?statuses.get(status):'確認状況不明',
   waived:status==='waived',tone:status==='paid'?'paid':status==='unpaid'?'waiting':'other'};
 });
 // Separate requests can straddle a receipt/revision change. Do not show
 // a contradictory family total: the selected child's current row must match.
 const familySelected=rows.filter(r=>r.athlete_id===selectedId);
 if(selected.length!==familySelected.length||selected.length>1||
   selected.length===1&&(amountOf(selected[0].amount)!==amountOf(familySelected[0].amount)||
     selected[0].payment_status!==familySelected[0].payment_status||
     ['base_amount','discount_amount','sibling_discount_amount'].some(f=>Object.hasOwn(selected[0],f)&&amountOf(selected[0][f])!==amountOf(familySelected[0][f]))||
     Object.hasOwn(selected[0],'course_name')&&selected[0].course_name!==familySelected[0].course_name))throw Error('Invoice changed during read');
 const complete=valid&&seen.size===children.length&&[total,paid,waiting].every(validYen);
 return {month:labelMonth(month),rows:summary,missing:children.length-seen.size,complete,
   total:complete?formatYen(total):null,paid:complete?formatYen(paid):null,waiting:complete?formatYen(waiting):null,
   sibling:complete&&discountKnown&&validYen(sibling)?formatYen(sibling):null,
   other:complete&&discountKnown&&validYen(other)?formatYen(other):null};
}

function el(parent,tag,value,cls){
 const node = parent.ownerDocument.createElement(tag);
 if(value)node.textContent=value;
 if(cls)node.className=cls;
 parent.append(node);
 return node;
}

function renderFamilyOverview(root,family){
 if(!family)return;
 const panel=el(root,'section',null,'fee-family-v1');panel.dataset.familyFeeV1='';
 el(panel,'h3','ご家族の今月の月謝（同じチーム）');
 if(family.kind==='error'){el(panel,'p','ご家族分の合計を確認できませんでした。個別の明細を確認するか、月謝の状況を更新してください。','fee-guide-v1');return;}
 const value=family.value;
 el(panel,'p',value.month,'fee-guide-v1');
 if(value.complete){
  const totals=el(panel,'dl',null,'fee-family-totals-v1');
  for(const [label,amount] of [['月謝の合計（免除分を除く）',value.total],['支払い確認済み',value.paid],['コーチ確認待ち',value.waiting]]){
   el(totals,'dt',label);el(totals,'dd',amount);
  }
  if(value.sibling!==null){el(totals,'dt','兄弟割の合計');el(totals,'dd',value.sibling);}
  if(value.other!==null&&value.other!=='0円'){el(totals,'dt','その他の割引の合計');el(totals,'dd',value.other);}
 }else{
  el(panel,'p',value.missing?value.missing+'人分の今月の月謝が表示されていないため、家族の合計はまだ確認できません。':'金額・確認状況に不明な項目があるため、家族の合計は表示しません。','fee-guide-v1');
 }
 const list=el(panel,'div',null,'fee-family-children-v1');
 for(const child of value.rows){
  const row=el(list,'div',null,'fee-family-child-v1');
  const name=el(row,'strong',child.name);name.className='fee-family-name-v1';
  if(child.course)el(row,'p',child.course,'fee-guide-v1');
  el(row,'span',child.waived?'免除（支払い不要）':child.amount,'fee-family-amount-v1');
  el(row,'small',child.status,'fee-state-v1').dataset.tone=child.tone;
 }
 el(panel,'p','コーチ確認待ちは未払いと同じではありません。すでに支払っている場合は払い直さず、確認をお待ちください。','fee-guide-v1');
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
 renderFamilyOverview(root,state.family);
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
  if(fee.course){el(dl,'dt','コース');el(dl,'dd',fee.course);}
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
