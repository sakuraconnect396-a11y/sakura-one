// The server is authoritative. This editor changes settings, never issues a bill.
const yen=new Intl.NumberFormat('ja-JP');
const key=(a,b)=>JSON.stringify([a,b].sort());
const validId=id=>typeof id==='string'&&id.length>0;
const validYen=n=>Number.isInteger(n)&&n>=0&&n<=2147483647;
const normalized=state=>JSON.stringify([
 state.enabled,state.rules.map(r=>[key(r.course_a,r.course_b),r.discount]).sort(),
 state.pairs.map(p=>key(p.athlete_a,p.athlete_b)).sort()
]);
const validState=s=>Number.isSafeInteger(s?.revision)&&s.revision>=0&&typeof s.enabled==='boolean'&&
 Array.isArray(s.rules)&&s.rules.every(r=>r&&validId(r.course_a)&&validId(r.course_b)&&validYen(r.discount))&&
 Array.isArray(s.pairs)&&s.pairs.every(p=>p&&validId(p.athlete_a)&&validId(p.athlete_b));
export function coachSiblingFeesApi({request,list,team,active}){
 const rpc=(name,data)=>request('/rest/v1/rpc/'+name,{method:'POST',body:JSON.stringify({p_team_id:team,...data})});
 const read=()=>rpc('get_sibling_fee_settings_v1');
 return {
  read,
  async load(){
   const state=await read();
   if(!active())return null;
   const [courses,athletes]=await Promise.all([
    list('fee_courses',{team_id:'eq.'+team,select:'id,name,monthly_fee,active',order:'name,id'},active),
    list('athletes',{team_id:'eq.'+team,select:'id,name,grade,status',order:'name,id'},active)
   ]);
   return {state,courses,athletes};
  },
  save:state=>rpc('set_sibling_fee_settings_v1',{p_revision:state.revision,p_enabled:state.enabled,p_rules:state.rules,p_pairs:state.pairs})
 };
}
export function mountCoachSiblingFees(root,{api,active,teamLabel,onSaved=()=>{},openCourseSettings=null}){
 const doc=root.ownerDocument;
 const el=(parent,tag,text)=>{const node=doc.createElement(tag);if(text)node.textContent=text;parent.append(node);return node;};
 const button=(parent,label,run)=>{const b=el(parent,'button',label);b.type='button';b.className='soft';b.onclick=run;return b;};
 const alert=(parent,message)=>{const p=el(parent,'p',message);p.setAttribute('role','status');return p;};
 let generation=0,refreshCurrent=null,pendingCatalogRefresh=false;
 const current=n=>n===generation&&active();
 const refreshCatalog=()=>{if(!active())return;pendingCatalogRefresh=true;refreshCurrent?.();};
 async function load(focus=false){
  if(!active())return;
  const n=++generation;refreshCurrent=null;root.replaceChildren();alert(root,'兄弟割の設定を読み込んでいます…');
  try{
   const data=await api.load();
   if(!current(n))return;
   if(!validState(data?.state)||!Array.isArray(data.courses)||!Array.isArray(data.athletes))throw Error();
   draw(data,focus);
   if(pendingCatalogRefresh)refreshCurrent?.();
  }catch(error){
   if(!current(n))return;
   root.replaceChildren();
   const unavailable=error?.code==='PGRST202';
   alert(root,unavailable?'この環境では兄弟割の設定はまだ利用できません。既存の月謝はそのままです。':
    '兄弟割の設定を読み込めませんでした。権限や通信を確認してください。');
   const retry=button(root,'設定を読み直す',()=>load(true));
   if(focus)retry.focus();
  }
 }
 function draw({state,courses,athletes},focus){
  if(!active())return;
  const n=++generation;
  root.replaceChildren();
  el(root,'p','対象チーム：'+teamLabel);
  el(root,'p','確認した2人にだけ適用します。割引額は2人分の合計から引きます。発行済みの請求は変わりません。');
  const form=el(root,'form');form.noValidate=true;
  const fields=el(form,'fieldset');el(fields,'legend','このチームの兄弟割');
  const option=el(fields,'label'), enabled=el(option,'input');enabled.type='checkbox';enabled.checked=state.enabled;option.append(' このチームで兄弟割を使う');
  const courseMap=new Map(),athleteMap=new Map(),athleteNames=new Map();
  function updateMaps(nextCourses,nextAthletes){
   courseMap.clear();athleteMap.clear();athleteNames.clear();
   for(const c of nextCourses)if(c?.id)courseMap.set(c.id,c);
   for(const a of nextAthletes)if(a?.id){athleteMap.set(a.id,a);athleteNames.set(a.name,(athleteNames.get(a.name)||0)+1);}
  }
  updateMaps(courses,athletes);
  const courseName=c=>c.name+'（'+(validYen(c.monthly_fee)?yen.format(c.monthly_fee)+'円':'月額不明')+(c.active?'':'・無効')+'）';
  const athleteName=a=>[a.name,a.grade,a.status==='active'?'':'在籍外',athleteNames.get(a.name)>1?'ID末尾 '+a.id.slice(-6):''].filter(Boolean).join(' ／ ');
  function addChoice(box,label,map,format,listed,value){
   const wrap=el(box,'label',label),select=el(wrap,'select');
   select.setAttribute('aria-label',label);
   select.refreshSiblingChoice=(next=select.value)=>{
    select.replaceChildren();
    el(select,'option',map===courseMap?'月謝コースを選択':'選手を選択').value='';
    for(const entry of map.values())if(listed(entry)||entry.id===next)el(select,'option',format(entry)).value=entry.id;
    if(next&&!map.has(next))el(select,'option','現在は選べない登録（削除してください）').value=next;
    select.value=next||'';select.disabled=select.options.length===1;
   };
   select.refreshSiblingChoice(value);return select;
  }
  function addList(title,items,isRule){
   const group=el(fields,'fieldset');el(group,'legend',title);
   const rows=el(group,'div'), empty=el(group,'p',isRule?'登録済みの組み合わせはありません。':'確認済みの2人組はありません。');
   const itemsByRow=new Map();
   const guide=el(group,'div');
   el(guide,'p',isRule?'有効な月謝コースがありません。週1回・フリーなどの月謝コースを先に登録すると、兄弟割を設定できます。':'在籍選手が2人以上登録されると、きょうだいを設定できます。');
   if(isRule){
    if(openCourseSettings)button(guide,'月謝コースの設定へ',openCourseSettings);
    else el(guide,'p','月謝コースを先に登録してください。登録済みの月謝・兄弟割は変更されません。');
   }
   const add=button(group,isRule?'コースの組み合わせを追加':'確認した2人組を追加',()=>append({},true));
   function refresh(){
    const available=isRule?[...courseMap.values()].some(c=>c.active===true):[...athleteMap.values()].filter(a=>a.status==='active').length>=2;
    guide.hidden=available;add.disabled=!available;add.hidden=!available;
    for(const [row,entry] of itemsByRow){entry.one.refreshSiblingChoice();entry.two.refreshSiblingChoice();row.updateSiblingTotal?.();}
   }
   refresh();
   function append(item,giveFocus=false){
    const row=el(rows,'fieldset');row.className='sibling-editor-row-v1';
    el(row,'legend',isRule?'コースの組み合わせ':'確認したきょうだい');
    const map=isRule?courseMap:athleteMap,format=isRule?courseName:athleteName;
    const listed=isRule?c=>c.active===true:a=>a.status==='active';
    const one=addChoice(row,isRule?'1人目のコース':'1人目の選手',map,format,listed,isRule?item.course_a:item.athlete_a);
    const two=addChoice(row,isRule?'2人目のコース':'2人目の選手',map,format,listed,isRule?item.course_b:item.athlete_b);
    let amount;
    if(isRule){
     const wrapped=el(row,'label','2人分の合計から引く額（円）');
     amount=el(wrapped,'input');amount.type='number';amount.min='0';amount.step='1';amount.max='2147483647';
     amount.inputMode='numeric';amount.value=item.discount??'';
     const total=alert(row,'');total.className='sibling-rule-estimate-v1';
     const updateTotal=()=>{
      const a=courseMap.get(one.value),b=courseMap.get(two.value),discount=amount.valueAsNumber;
      if(!a||!b||!validYen(a.monthly_fee)||!validYen(b.monthly_fee)||!validYen(discount)){
       total.textContent='コースと割引額を入力すると、2人分の月謝の目安を表示します。';return;
      }
      const base=a.monthly_fee+b.monthly_fee;
      if(discount>base){total.textContent='割引額が2人分の月謝の合計を超えています。';return;}
      total.textContent=(enabled.checked?'兄弟割適用後の2人分の目安：':'兄弟割を使う場合の2人分の目安：')+
       yen.format(base-discount)+'円（'+yen.format(base)+'円 − '+yen.format(discount)+'円。個別割引前'+(enabled.checked?'':'／現在は兄弟割オフ')+'）';
     };
     one.addEventListener('change',updateTotal);two.addEventListener('change',updateTotal);amount.addEventListener('input',updateTotal);
     enabled.addEventListener('change',updateTotal);row.updateSiblingTotal=updateTotal;updateTotal();
    }
    button(row,isRule?'この組み合わせを削除':'この2人組を削除',()=>{
     if(row.updateSiblingTotal)enabled.removeEventListener('change',row.updateSiblingTotal);
     row.remove();itemsByRow.delete(row);empty.hidden=itemsByRow.size!==0;add.focus();
    });
    itemsByRow.set(row,{one,two,amount});empty.hidden=true;
    if(giveFocus)one.focus();
   }
   for(const item of items)append(item);
   return {values:()=>[...itemsByRow.values()],refresh};
  }
  const rules=addList('コースの組み合わせ別の割引',state.rules,true);

  el(fields,'p','同じ選手を複数の組には登録できません。3人以上は自動で組み合わせず、個別に確認してください。');
  const pairs=addList('コーチが確認した2人組',state.pairs,false);
  const submit=el(fields,'button','兄弟割の設定を保存');submit.type='submit';submit.className='primary';
  const message=alert(form,'');message.tabIndex=-1;
  const recover=el(form,'div');
  const catalogStatus=alert(root,'');
  const catalogRecovery=el(root,'div');
  const refreshButton=button(root,'コース・選手一覧を更新',refreshCatalog);
  form.before(refreshButton,catalogStatus,catalogRecovery);
  let refreshing=false,stale=false;
  function syncCatalogState(){submit.disabled=stale||refreshing;refreshButton.disabled=refreshing||fields.disabled;}
  refreshCurrent=async()=>{
   if(!current(n))return;
   stale=true;syncCatalogState();
   if(fields.disabled){catalogStatus.textContent='保存結果を確認してから、コース・選手一覧を更新してください。';return;}
   if(refreshing)return;
   refreshing=true;pendingCatalogRefresh=false;syncCatalogState();catalogRecovery.replaceChildren();
   catalogStatus.textContent='コース・選手一覧を確認中…（入力は保持します）';
   try{
    const data=await api.load();
    if(!current(n))return;
    if(!validState(data?.state)||!Array.isArray(data.courses)||!Array.isArray(data.athletes))throw Error();
    if(data.state.revision!==state.revision||normalized(data.state)!==normalized(state)){
     catalogStatus.textContent='別の兄弟割設定が保存されています。入力を確認してから、最新の設定を読み直してください。';
     button(catalogRecovery,'未保存の入力を破棄して最新の設定を読み直す',()=>load(true));return;
    }
    updateMaps(data.courses,data.athletes);rules.refresh();pairs.refresh();stale=false;
    catalogStatus.textContent='コース・選手一覧を更新しました。入力中の変更は保持しています。';
   }catch(e){
    if(!current(n))return;
    if(e?.isAccessError){refreshCurrent=null;root.replaceChildren();alert(root,'現在は兄弟割の設定を確認できません。権限をご確認ください。');return;}
    catalogStatus.textContent='一覧を更新できませんでした。入力は保持しています。もう一度更新してください。';
   }finally{
    if(current(n)){refreshing=false;syncCatalogState();if(pendingCatalogRefresh)refreshCurrent?.();}
   }
  };
  if(focus)enabled.focus();
  function build(){
   const combinations=new Set(),ids=new Set();
   const inputRules=rules.values().map(({one,two,amount})=>{
    const a=courseMap.get(one.value),b=courseMap.get(two.value),discount=amount.valueAsNumber;
    if(!a||!b||!validYen(discount))throw Error('コースを2つ選び、割引額を0円以上の整数で入力してください。');
    if(enabled.checked&&discount>a.monthly_fee+b.monthly_fee)throw Error('割引額は2人分の月謝の合計以下にしてください。');
    const k=key(a.id,b.id);
    if(combinations.has(k))throw Error('同じコースの組み合わせが複数あります。1つにまとめてください。');
    combinations.add(k);return {course_a:a.id,course_b:b.id,discount};
   });
   const inputPairs=pairs.values().map(({one,two})=>{
    if(!athleteMap.has(one.value)||!athleteMap.has(two.value)||one.value===two.value)
     throw Error('きょうだいの2人は、別々の選手を選んでください。');
    if(ids.has(one.value)||ids.has(two.value))throw Error('同じ選手が複数の組にいます。1人につき1組にしてください。');
    ids.add(one.value);ids.add(two.value);return {athlete_a:one.value,athlete_b:two.value};
   });
   return {revision:state.revision,enabled:enabled.checked,rules:inputRules,pairs:inputPairs};
  }
  form.onsubmit=async event=>{
   event.preventDefault();
   if(fields.disabled||stale||refreshing||!current(n))return;
   recover.replaceChildren();
   let changes;
   try{changes=build();}catch(error){message.textContent=error.message;message.focus();return;}
   if(normalized(changes)===normalized(state)){message.textContent='変更はありません。保存済みの兄弟割設定がそのまま使われます。';message.focus();return;}
   onSaved();fields.disabled=true;syncCatalogState();message.textContent='保存しています…';message.focus();
   try{
    const saved=await api.save(changes);
    if(!current(n))return;
    if(!validState(saved)||saved.revision<=changes.revision||normalized(saved)!==normalized(changes))throw Error();
    state=saved;onSaved();fields.disabled=false;syncCatalogState();if(pendingCatalogRefresh)refreshCurrent?.();message.textContent='兄弟割の設定を保存しました。発行済みの月謝は変わりません。';
   }catch(error){
    if(!current(n))return;
    if(error?.code==='PT409'||error?.code==='40001'){
     message.textContent='ほかのコーチが設定を更新しました。保存せず、最新の設定を読み直してください。';
     button(recover,'最新の設定を読み直す',()=>load(true));return;
    }
    if(error?.isAccessError){
     root.replaceChildren();alert(root,'現在は兄弟割を変更できません。チームでの権限をご確認ください。');return;
    }
    if(error?.code==='22023'){
     message.textContent='コースや選手の登録内容が変わった可能性があります。最新の設定を読み直してください。';
     button(recover,'最新の設定を読み直す',()=>load(true));return;
    }
    message.textContent='保存できたか確認できませんでした。再送する前に保存状況を確認してください。';
    button(recover,'保存状況を確認する',async()=>{
     const check=recover.querySelector('button');check.disabled=true;
     try{
      const latest=await api.read();
      if(!current(n))return;
      if(!validState(latest))throw Error();
      if(latest.revision>changes.revision&&normalized(latest)===normalized(changes)){
       state=latest;onSaved();fields.disabled=false;syncCatalogState();if(pendingCatalogRefresh)refreshCurrent?.();recover.replaceChildren();
       message.textContent='保存済みの設定と一致しました。もう一度保存する必要はありません。';message.focus();return;
      }
      if(latest.revision===changes.revision){
       fields.disabled=false;syncCatalogState();if(pendingCatalogRefresh)refreshCurrent?.();recover.replaceChildren();
       message.textContent='現在の保存済み設定には変更が反映されていません。入力を確認して、必要なら保存を押してください。';message.focus();return;
      }
      message.textContent='別の変更が保存されています。最新の設定を読み直してください。';message.focus();
      recover.replaceChildren();button(recover,'最新の設定を読み直す',()=>load(true));
     }catch(e){
      if(current(n)){
       if(e?.isAccessError){root.replaceChildren();alert(root,'現在は兄弟割の設定を確認できません。権限をご確認ください。');return;}
       message.textContent='保存状況を確認できませんでした。通信が戻ってから確認してください。';check.disabled=false;
      }
     }
    });
   }
  };
 }
 const loaded=load();
 return {loaded,refreshCatalog};
}

const jstMonth=()=>new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Tokyo',year:'numeric',month:'2-digit'}).format(new Date());
const safeCount=value=>Number.isSafeInteger(value)&&value>=0;
// Older beta servers omit this optional field. Never invent a payment split.
function validBreakdown(rows,plan){
 if(!Array.isArray(rows))return false;
 const seen=new Set();let count=0,amount=0;
 for(const row of rows){
  if(!row||!['bank','cash'].includes(row.payment_method)||!safeCount(row.count)||!row.count||!safeCount(row.amount))return false;
  if(row.due_date!==null){
   if(typeof row.due_date!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(row.due_date))return false;
   const date=new Date(row.due_date+'T00:00:00Z');
   if(!Number.isFinite(date.valueOf())||date.toISOString().slice(0,10)!==row.due_date)return false;
  }
  const key=row.payment_method+'|'+row.due_date;
  if(seen.has(key))return false;
  seen.add(key);count+=row.count;amount+=row.amount;
 }
 return count===plan.new_count&&amount===plan.amount;
}
export function mountCoachFeePreview(root,{preview,issue,readReceipt,active,initialMonth=jstMonth()}){
 const doc=root.ownerDocument;
 const el=(parent,tag,text)=>{const node=doc.createElement(tag);if(text)node.textContent=text;parent.append(node);return node;};
 el(root,'h3','月謝を発行する前に確認');
 el(root,'p','保存済みの設定で、新しく発行する月謝を試算します。確認だけでは発行されません。');
 const form=el(root,'form');
 const label=el(form,'label','何月分の月謝か');
 const month=el(label,'input');month.type='month';month.required=true;
 month.min='2000-01';month.max='2099-12';month.value=initialMonth;
 const submit=el(form,'button','発行予定を確認する');submit.type='submit';submit.className='soft';
 const status=el(root,'p');status.setAttribute('role','status');
 const output=el(root,'div');output.tabIndex=-1;
 const actions=el(root,'div');
 let generation=0,pending=null;
 const live=n=>active()&&n===generation;
 const show=message=>{status.textContent=message;status.tabIndex=-1;status.focus();};
 const button=(parent,label,run,style='soft')=>{
  const b=el(parent,'button',label);b.type='button';b.className=style;b.onclick=run;return b;
 };
 function clear(){
  if(pending)return;
  ++generation;output.replaceChildren();actions.replaceChildren();status.textContent='';submit.disabled=false;
 }
 function unlock(){pending=null;month.disabled=false;submit.disabled=false;actions.replaceChildren();}
 function resultMatches(receipt,plan){
  return receipt?.billing_month===plan.billing_month&&receipt.issued_count===plan.new_count&&receipt.amount===plan.amount;
 }
 function finish(plan){
  unlock();output.replaceChildren();
  show(yen.format(plan.new_count)+'人分の月謝を発行しました。合計 '+yen.format(plan.amount)+'円。既に発行済みの月謝は変更していません。');
 }
 function offerStatus(plan,n){
  actions.replaceChildren();
  button(actions,'発行結果を確認する',async event=>{
   const control=event.currentTarget;control.disabled=true;
   try{
    const found=await readReceipt(pending);
    if(!live(n))return;
    if(resultMatches(found,plan)){finish(plan);return;}
    if(found!==null)throw Error();
    show('この操作の発行結果はまだ見つかりません。内容を確認して、必要なら同じ操作を再試行してください。');
    actions.replaceChildren();
    button(actions,'同じ発行を再試行する',()=>send(plan,n));
    button(actions,'もう一度結果を確認する',()=>{offerStatus(plan,n);actions.querySelector('button')?.click();});
   }catch(error){
    if(!live(n))return;
    if(error?.isAccessError){unlock();output.replaceChildren();show('現在は発行結果を確認できません。チームでの権限をご確認ください。');return;}
    show('発行結果を読み込めませんでした。通信が戻ってから確認してください。');control.disabled=false;
   }
  });
 }
 async function send(plan,n){
  if(!live(n)||!pending)return;
  actions.replaceChildren();
  show('月謝を発行しています…');
  try{
   const result=await issue(plan,pending);
   if(!live(n))return;
   if(!resultMatches(result,plan))throw Error();
   finish(plan);
  }catch(error){
   if(!live(n))return;
   if(error?.code==='PT409'||error?.code==='22023'||error?.code==='PGRST202'||error?.isAccessError){
    unlock();output.replaceChildren();
    show(error?.code==='PT409'?'発行予定が変わったため、今回の操作では発行していません。「発行予定を確認する」を押し直してください。':
     'この操作では発行できませんでした。チームでの権限や利用環境をご確認ください。');
    return;
   }
   show('発行できたか確認できませんでした。再送する前に発行結果を確認してください。');
   offerStatus(plan,n);
  }
 }

 month.oninput=clear;
 form.onsubmit=async event=>{
  event.preventDefault();
  if(!active()||submit.disabled||pending)return;
  clear();
  const value=month.value;
  if(!/^20\d{2}-(0[1-9]|1[0-2])$/.test(value)){status.textContent='2000年1月から2099年12月までの年月を選んでください。';return;}
  const n=generation;
  submit.disabled=true;
  status.textContent='発行予定を確認しています…';
  try{
   const result=await preview(value+'-01');
   if(!active()||n!==generation)return;
   if(result?.billing_month!==value+'-01'||!['new_count','existing_count','pair_count','sibling_discount','amount'].every(k=>safeCount(result[k]))
      ||result.pair_count>Math.floor(result.new_count/2)
      ||('payment_breakdown' in result&&!validBreakdown(result.payment_breakdown,result))
      ||('coverage' in result&&(!result.coverage||!safeCount(result.coverage.unassigned_count)||!safeCount(result.coverage.inactive_course_count)
         ||!Number.isSafeInteger(result.coverage.unassigned_count+result.coverage.inactive_course_count))))throw Error();
   status.textContent='';
   const [year,m]=value.split('-');
   el(output,'h4',year+'年'+Number(m)+'月分の発行予定');
   const totals=el(output,'ul');
   el(totals,'li','新たに発行：'+yen.format(result.new_count)+'人分');
   el(totals,'li','発行済み（変更なし）：'+yen.format(result.existing_count)+'人分');
   el(totals,'li','兄弟割：'+yen.format(result.pair_count)+'組、合計 '+yen.format(result.sibling_discount)+'円引き');
   el(totals,'li','新たに発行する月謝の合計：'+yen.format(result.amount)+'円');
   if(result.new_count){
    el(output,'h4','支払い方法・期限ごとの内訳');
    if(Array.isArray(result.payment_breakdown)){
     const breakdown=el(output,'ul');
     for(const row of result.payment_breakdown){
      const method=row.payment_method==='bank'?'銀行振込':'現金手渡し';
      const due=row.due_date?row.due_date.replace(/^(\d{4})-(\d{2})-(\d{2})$/,(_,y,m,d)=>y+'年'+Number(m)+'月'+Number(d)+'日'):'期限の指定なし・未設定';
      el(breakdown,'li',method+'：'+yen.format(row.count)+'人分、'+yen.format(row.amount)+'円（'+due+'）');
     }
    }else el(output,'p','この環境では方法別の内訳を取得できません。上の合計のみ確認できます。');
   }
   const omitted=result.coverage?result.coverage.unassigned_count+result.coverage.inactive_course_count:0;
   if(result.coverage){
    if(omitted){
     el(output,'h4','発行対象外の在籍選手');
     const missing=el(output,'ul');
     el(missing,'li','月謝コース未設定：'+yen.format(result.coverage.unassigned_count)+'人');
     el(missing,'li','無効な月謝コース：'+yen.format(result.coverage.inactive_course_count)+'人');
     el(output,'p','この選手には今回は発行されません。必要に応じて「月謝コースと選手の設定」を確認し、設定後に発行予定を読み直してください。');
    }else el(output,'p','未発行の在籍選手で、月謝コース未設定・無効なコースの選手はいません。');
   }else el(output,'p','この環境では月謝コース未設定の人数を取得できません。');
   if(!result.new_count)el(output,'p','この月に新しく発行する対象はありません。');
   el(output,'p','片方が発行済み、個別割引ありなどの場合は、兄弟割は適用されません。');
   if(result.new_count&&issue&&readReceipt&&/^[0-9a-f]{64}$/.test(result.snapshot||'')){
    const consent=el(actions,'label'), check=el(consent,'input');check.type='checkbox';
    consent.append(' この月の人数と金額を確認しました');
    let excludedCheck=null;
    if(omitted){
     const excluded=el(actions,'label');excludedCheck=el(excluded,'input');excludedCheck.type='checkbox';
     excluded.append(' 対象外の'+yen.format(omitted)+'人には今回は発行されないことを確認しました');
    }
    const ready=()=>check.checked&&(!excludedCheck||excludedCheck.checked);
    const confirm=button(actions,'この内容で月謝を発行する',()=>{
     if(!live(n)||pending||!ready())return;
     try{pending=globalThis.crypto.randomUUID();}
     catch{show('このブラウザでは発行できません。安全な接続で開き直してください。');return;}
     month.disabled=true;submit.disabled=true;
     send(result,n);
    },'primary');
    confirm.disabled=true;
    check.onchange=()=>{confirm.disabled=!ready();};
    if(excludedCheck)excludedCheck.onchange=()=>{confirm.disabled=!ready();};
   }
   output.focus();
  }catch(error){
   if(!active()||n!==generation)return;
   status.textContent=error?.code==='PGRST202'?'この環境では発行前の確認はまだ使えません。月謝は変更されていません。':
    error?.isAccessError?'現在はこのチームの発行予定を確認できません。':
    '発行予定を読み込めませんでした。通信を確認して、もう一度お試しください。';
  }finally{if(active()&&n===generation)submit.disabled=false;}
 };
 return {clear};
}
