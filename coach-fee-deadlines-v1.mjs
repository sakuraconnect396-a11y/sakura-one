const methodName={bank:'銀行振込',cash:'現金手渡し'};
const same=(a,b)=>a===null&&b===null||a!=null&&b!=null&&a.deadline_type===b.deadline_type&&a.month_offset===b.month_offset&&a.deadline_day===b.deadline_day;
function normalize(row){
 if(!row)return null;
 const {deadline_type,month_offset,deadline_day}=row;
 if(!['specific_day','month_end','none'].includes(deadline_type)||![-1,0].includes(month_offset)||
  (deadline_type==='specific_day'?!(Number.isInteger(deadline_day)&&deadline_day>=1&&deadline_day<=31):deadline_day!==null))throw Error('invalid deadline');
 return {deadline_type,month_offset,deadline_day};
}
export function deadlineExample(month,rule){
 if(!/^\d{4}-\d{2}$/.test(month)||!rule)return '';
 const [year,m]=month.split('-').map(Number);
 if(year<2000||year>2099||m<1||m>12)return '';
 if(rule.deadline_type==='none')return '期限なし';
 const target=new Date(Date.UTC(year,m-1+rule.month_offset,1));
 const y=target.getUTCFullYear(),n=target.getUTCMonth();
 const last=new Date(Date.UTC(y,n+1,0)).getUTCDate();
 const day=rule.deadline_type==='month_end'?last:Math.min(last,rule.deadline_day);
 return y+'年'+(n+1)+'月'+day+'日';
}
export function coachFeeDeadlinesApi({rpc,list,team,active}){
 return {read:()=>list('fee_deadlines',{team_id:'eq.'+team,select:'payment_method,deadline_type,month_offset,deadline_day'},active),
  save:(method,next,expected)=>rpc('set_fee_deadline_v1',{p_payment_method:method,p_deadline_type:next.deadline_type,p_month_offset:next.month_offset,p_deadline_day:next.deadline_day,p_expected:expected})};
}
export function mountCoachFeeDeadlines(root,{api,active=()=>root.isConnected,onChanged=()=>{},now=new Date()}){
 const doc=root.ownerDocument;
 const el=(p,t,txt)=>{const x=doc.createElement(t);if(txt)x.textContent=txt;p.append(x);return x;};
 const label=(p,txt,t)=>{const x=el(el(p,'label',txt),t);x.setAttribute('aria-label',txt);return x;};
 const option=(p,id,txt)=>{const x=el(p,'option',txt);x.value=id;};
 const button=(p,txt)=>{const b=el(p,'button',txt);b.type='button';b.className='soft';return b;};
 el(root,'h4','月謝の支払期限');
 el(root,'p','銀行振込と現金手渡しは、別々の期限に設定できます。これから発行する月謝に反映し、発行済みの月謝は変更しません。');
 const method=label(root,'支払い方法','select');for(const k of ['bank','cash'])option(method,k,methodName[k]);
 const status=el(root,'p');status.setAttribute('role','status');
 const form=el(root,'form'),type=label(form,'期限の種類','select');
 option(type,'none','期限なし');option(type,'specific_day','毎月の指定日');option(type,'month_end','月末');
 const monthOffset=label(form,'支払う月','select');option(monthOffset,'0','当月');option(monthOffset,'-1','前月');
 const day=label(form,'支払日（1〜31）','input');day.type='number';day.min='1';day.max='31';day.step='1';
 el(form,'p','指定日がない月は月末になります。');
 const sample=label(form,'確認する月謝の年月','input');sample.type='month';
 sample.min='2000-01';sample.max='2099-12';sample.value=new Intl.DateTimeFormat('sv-SE',{year:'numeric',month:'2-digit',timeZone:'Asia/Tokyo'}).format(now);
 const example=el(form,'p');example.setAttribute('role','status');
 const confirm=label(form,'今後発行する月謝の期限変更を確認しました','input');confirm.type='checkbox';
 const save=button(form,'支払期限を保存');save.type='submit';
 const reload=button(root,'期限設定を読み直す');reload.hidden=true;
 let rows=new Map(),ready=false,busy=false,attempt=null;
 function current(){return rows.get(method.value)??null;}
 function draft(){try{return normalize({deadline_type:type.value,month_offset:type.value==='none'?0:Number(monthOffset.value),deadline_day:type.value==='specific_day'&&day.value!==''?Number(day.value):null});}catch{return null;}}
 function refresh(){
  const value=draft(),before=current();
  method.disabled=busy||!!attempt;form.hidden=!ready;
  monthOffset.parentElement.hidden=type.value==='none';day.parentElement.hidden=type.value!=='specific_day';
  for(const x of [type,monthOffset,day,confirm])x.disabled=busy||!!attempt;
  const changed=!!value&&!(same(before,value)||(!before&&value.deadline_type==='none'));
  confirm.disabled=busy||!!attempt||!changed;
  save.disabled=busy||!!attempt||!ready||!changed||!confirm.checked;
  example.textContent=value?'期限の例：'+(deadlineExample(sample.value,value)||'確認する年月を選んでください。'):'支払日を1〜31の整数で入力してください。';
  reload.disabled=busy;
 }
 function fill(){
  const row=current();type.value=row?.deadline_type??'none';monthOffset.value=String(row?.month_offset??0);day.value=row?.deadline_day??'';confirm.checked=false;refresh();
 }
 function setRows(result){
  if(!Array.isArray(result))throw Error('invalid settings');
  const next=new Map();
  for(const row of result){if(!Object.hasOwn(methodName,row.payment_method)||next.has(row.payment_method))throw Error('invalid setting');next.set(row.payment_method,normalize(row));}
  rows=next;
 }
 async function load(){
  if(busy||!active())return;busy=true;refresh();
  try{
   setRows(await api.read());if(!active())return;
   const requested=attempt;attempt=null;ready=true;reload.hidden=true;fill();
   status.textContent=requested?(same(rows.get(requested.method),requested.value)?'指定した期限が保存されていることを確認しました。':'指定した期限は保存されていません。現在の設定を確認してください。'):
    current()?'保存済みの設定です。':'未設定です。現時点では期限なしとして扱います。';
   if(requested)onChanged();
  }catch{if(active()){status.textContent='期限設定を読み込めませんでした。通信を確認して読み直してください。';reload.hidden=false;}}
  finally{if(active()){busy=false;refresh();}}
 }
 method.onchange=()=>{status.textContent=current()?'保存済みの設定です。':'未設定です。現時点では期限なしとして扱います。';fill();};
 for(const x of [type,monthOffset,day])x.oninput=()=>{confirm.checked=false;refresh();};sample.oninput=confirm.onchange=refresh;
 reload.onclick=load;
 form.onsubmit=async e=>{
  e.preventDefault();if(!active()||save.disabled)return;
  const methodKey=method.value,value=draft(),before=current();attempt={method:methodKey,value};busy=true;refresh();
  try{
   const result=normalize(await api.save(methodKey,value,before));if(!active())return;
   if(!same(result,value))throw Error('unexpected result');
   rows.set(methodKey,result);attempt=null;reload.hidden=true;fill();
   status.textContent='支払期限を保存しました。発行済みの月謝は変わりません。';onChanged();
  }catch(e){if(active()){
   if(e?.code==='PGRST202'||e?.code==='42501'||e?.code==='22023'){attempt=null;confirm.checked=false;status.textContent='期限を変更できませんでした。権限や入力内容を確認してください。';}
   else{status.textContent='保存結果を確認できませんでした。再保存の前に設定を読み直してください。';reload.hidden=false;onChanged();}
  }}
  finally{if(active()){busy=false;refresh();}}
 };
 load();
}
