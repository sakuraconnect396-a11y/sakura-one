// The authenticated transport is supplied by the team panel; the demo supplies a local fixture.
export function coachFeeEnrollmentApi({rpc,list,team,active}){
 return {
  catalog:async()=> {
   const [courses,athletes]=await Promise.all([
    list('fee_courses',{team_id:'eq.'+team,active:'eq.true',select:'id,name,monthly_fee',order:'name,id'},active),
    list('athletes',{team_id:'eq.'+team,status:'eq.active',select:'id,name,grade',order:'name,id'},active),
   ]);
   if(!Array.isArray(courses)||!Array.isArray(athletes))throw Error();
   return {courses,athletes};
  },
  create:({id,name,monthly_fee})=>rpc('create_fee_course_v1',{p_course_id:id,p_name:name,p_monthly_fee:monthly_fee}),
  updatePrice:({id,oldAmount,newAmount})=>rpc('update_fee_course_price_v1',{p_course_id:id,p_expected_monthly_fee:oldAmount,p_monthly_fee:newAmount}),
  read:id=>rpc('get_fee_enrollment_v1',{p_athlete_id:id}),
  readPreference:id=>rpc('get_family_course_preference_for_coach_v1',{p_athlete_id:id}),
  save:(id,course,method,before)=>rpc('save_fee_enrollment_v1',{
   p_athlete_id:id,p_course_id:course,p_payment_method:method,p_expected:before
  }),
 };
}

export function mountCoachFeeEnrollment(root,{api,active,onChanged=()=>{}}){
 const doc=root.ownerDocument;
 const el=(parent,tag,text)=>{const n=doc.createElement(tag);if(text)n.textContent=text;parent.append(n);return n;};
 const button=(p,name)=>{const b=el(p,'button',name);b.type='button';b.className='soft';return b;};
 const field=(p,name,tag)=>{const field=el(el(p,'label',name),tag);field.setAttribute('aria-label',name);return field;};
 const option=(p,id,label)=>{const n=el(p,'option',label);n.value=id;return n;};
 const yen=new Intl.NumberFormat('ja-JP');
 const note=(p)=>{const t=el(p,'p');t.setAttribute('role','status');return t;};
 el(root,'p','選手ごとの月謝コースと支払い方法を登録します。ここでは月謝を発行しません。発行済みの月謝も変わりません。');
 const readStatus=note(root), retry=button(root,'一覧を読み直す');
 const panels=el(root,'div');panels.hidden=true;
 const createForm=el(panels,'form');el(createForm,'h4','月謝コースを追加');
 el(createForm,'p','チームごとにコース名と月額を自由に設定できます。小学生・中高生などで料金が異なる場合は、別のコースとして登録してください。');
 const name=field(createForm,'コース名','input');name.maxLength=60;name.required=true;name.placeholder='例：小学生 週1回';
 const amount=field(createForm,'月額（円）','input');amount.inputMode='numeric';amount.maxLength=10;amount.required=true;
 const create=button(createForm,'コースを追加する');create.type='submit';
 const createStatus=note(createForm), courseCheck=button(createForm,'コースの登録結果を確認する');courseCheck.hidden=true;
 const restoreCourse=button(createForm,'前回の入力に戻す');restoreCourse.hidden=true;
 const priceForm=el(panels,'form');el(priceForm,'h4','登録済みコースの月額を変更');
 el(priceForm,'p','このコースを利用する全選手の、これから発行する月謝に反映します。発行済みの月謝は変わりません。');
 const priceCourse=field(priceForm,'変更するコース','select');
 const priceAmount=field(priceForm,'変更後の月額（円）','input');priceAmount.inputMode='numeric';priceAmount.maxLength=10;
 const priceEstimate=note(priceForm);
 const confirmPrice=field(priceForm,'今後発行する月謝の変更を確認しました','input');confirmPrice.type='checkbox';
 const priceSave=button(priceForm,'コースの月額を変更する');priceSave.type='submit';
 const priceStatus=note(priceForm),priceCheck=button(priceForm,'月額の変更結果を確認する');priceCheck.hidden=true;
 priceForm.hidden=typeof api.updatePrice!=='function';
 const form=el(panels,'form');el(form,'h4','選手にコースを割り当てる');
 const search=field(form,'選手名・学年で絞り込む','input');search.type='search';search.placeholder='例：中学1年';
 const findStatus=note(form);
 const athlete=field(form,'対象の選手','select');athlete.required=true;
 const inputs=el(form,'fieldset');inputs.hidden=true;
 const legend=el(inputs,'legend','選手の月謝設定');
 const preference=el(inputs,'p');preference.setAttribute('role','status');
 el(inputs,'small','共有された通い方・対象区分を参考に、チームの月謝コースを選んでください。自動で請求やコース割当は変更しません。');
 const course=field(inputs,'月謝コース','select');course.required=true;
 const payment=field(inputs,'支払い方法','select');payment.required=true;
 option(payment,'','選んでください');option(payment,'bank','銀行振込');option(payment,'cash','現金手渡し');
 const statusInfo=el(inputs,'p');
 const estimate=note(inputs);
 const save=button(inputs,'選手の月謝設定を保存');save.type='submit';
 const status=note(form);
 const readAgain=button(form,'保存状況を確認・読み直す');readAgain.hidden=true;
 let courses=[],athletes=[],generation=0,busy=false,before,requested,courseDraft=null,priceAttempt=null,beforePreference;
 const live=n=>active()&&n===generation;
 const match=(a,b)=>a?.id===b?.id&&a?.name===b?.name&&a?.monthly_fee===b?.monthly_fee;
 function syncCourses(preferred=course.value){
  course.replaceChildren();option(course,'','選んでください');
  for(const c of courses)option(course,c.id,c.name+'（'+yen.format(c.monthly_fee)+'円）');
  course.value=courses.some(c=>c.id===preferred)?preferred:'';
 }
 function selectedPrice(){return courses.find(c=>c.id===priceCourse.value);}
 function refreshPrice(){
  const selected=selectedPrice(),v=priceAmount.value.normalize('NFKC').trim(),n=Number(v);
  const valid=/^\d{1,10}$/.test(v)&&n<=2147483647;
  priceEstimate.textContent=selected?(valid?'現在 '+yen.format(selected.monthly_fee)+'円 → 変更後 '+yen.format(n)+'円': '0円以上の整数を入力してください。'):'変更するコースを選んでください。';
  priceCourse.disabled=busy||!!priceAttempt;priceAmount.disabled=busy||!!priceAttempt||!selected;
  confirmPrice.disabled=busy||!!priceAttempt||!selected||!valid||n===selected?.monthly_fee;
  priceSave.disabled=busy||!!priceAttempt||!selected||!valid||n===selected?.monthly_fee||!confirmPrice.checked;
  priceCheck.disabled=busy;
 }
 function resetPrice(){
  priceAmount.value=selectedPrice()?String(selectedPrice().monthly_fee):'';
  confirmPrice.checked=false;refreshPrice();
 }
 function syncPriceCourses(){
  const selected=priceCourse.value;
  priceCourse.replaceChildren();option(priceCourse,'','選んでください');
  for(const c of courses)option(priceCourse,c.id,c.name+'（'+yen.format(c.monthly_fee)+'円）');
  if(courses.some(c=>c.id===selected))priceCourse.value=selected;
  resetPrice();
 }
 priceCourse.onchange=()=>{priceStatus.textContent='';resetPrice();};
 priceAmount.oninput=()=>{confirmPrice.checked=false;refreshPrice();};
 confirmPrice.onchange=refreshPrice;
 function setPriceResult(item){
  courses=courses.map(c=>c.id===item.id?item:c);
  priceAttempt=null;priceCheck.hidden=true;syncPriceCourses();syncCourses();updateEstimate();onChanged();
 }
 priceForm.onsubmit=async event=>{
  event.preventDefault();if(!active()||priceSave.disabled)return;
  const c=selectedPrice(),attempt={id:c.id,oldAmount:c.monthly_fee,newAmount:Number(priceAmount.value.normalize('NFKC').trim())};
  const n=generation;priceAttempt=attempt;lock(true);priceStatus.textContent='月額を変更しています…';
  try{
   const item=await api.updatePrice(attempt);
   if(!live(n))return;
   if(item?.id!==attempt.id||item.monthly_fee!==attempt.newAmount)throw Error();
   setPriceResult(item);priceStatus.textContent='月額を変更しました。発行済みの月謝は変わりません。兄弟割の設定は開き直してください。';
  }catch(e){
   if(!live(n))return;
   if(e?.code==='PT422'||e?.code==='22023'||e?.code==='PGRST202'||e?.isAccessError){
    priceAttempt=null;confirmPrice.checked=false;
    priceStatus.textContent=e?.code==='PT422'?'登録済みの個別割引・兄弟割を下回る金額には変更できません。割引設定を確認してください。':'月額を変更できませんでした。権限・コース・入力内容を確認してください。';
   }else{
    priceCheck.hidden=false;priceStatus.textContent='変更結果を確認できませんでした。もう一度変更する前に結果を確認してください。';onChanged();
   }
  }finally{if(live(n))lock(false);}
 };
 priceCheck.onclick=async()=>{
  if(!active()||busy||!priceAttempt)return;
  const attempt=priceAttempt,n=generation;lock(true);
  try{
   const rows=await api.catalog();if(!live(n))return;
   const item=rows.courses.find(c=>c.id===attempt.id);
   courses=rows.courses;priceAttempt=null;priceCheck.hidden=true;syncPriceCourses();syncCourses();updateEstimate();onChanged();
   priceStatus.textContent=item?.monthly_fee===attempt.newAmount?'指定した月額が登録されていることを確認しました。兄弟割の設定は開き直してください。':
    item?'指定した月額は登録されていません。現在の金額を確認してから変更してください。':'このコースは一覧にありません。';
  }catch{if(live(n))priceStatus.textContent='変更結果を読み込めませんでした。通信を確認してもう一度お試しください。';}
  finally{if(live(n))lock(false);}
 };
 const athleteLabel=a=>a.grade?a.name+'（'+a.grade+'）':a.name;
 function syncAthletes(){
  const selected=athlete.value,q=search.value.trim().normalize('NFKC').toLowerCase();
  const matches=a=>!q||athleteLabel(a).normalize('NFKC').toLowerCase().includes(q);
  const filtered=athletes.filter(matches), current=athletes.find(a=>a.id===selected);
  athlete.replaceChildren();option(athlete,'',athletes.length?'選んでください':'在籍中の選手はいません');
  for(const a of athletes){
   if(a.id===selected||matches(a))option(athlete,a.id,athleteLabel(a));
  }
  if(current)athlete.value=current.id;
  const count=q?(filtered.length?filtered.length+'人が見つかりました。':'該当する選手はいません。'):
   '在籍中の選手：'+athletes.length+'人。';
  // Keep an edited selection across filter changes; explicitly distinguish it from the search result.
  findStatus.textContent=count+(current?'現在選択中：'+athleteLabel(current):'');
  legend.textContent=current?athleteLabel(current)+'の月謝設定':'選手の月謝設定';
 }
 search.oninput=syncAthletes;
 function updateEstimate(){
  const selected=courses.find(c=>c.id===course.value);
  const discount=before==null?0:before.discount_amount;
  const validDiscount=Number.isSafeInteger(discount)&&discount>=0;
  const validAmount=Number.isSafeInteger(selected?.monthly_fee)&&selected.monthly_fee>=0;
  const validMethod=payment.value==='cash'||payment.value==='bank';
  const changed=before==null||before.course_id!==course.value||before.payment_method!==payment.value;
  if(!selected)estimate.textContent='コースを選ぶと月額の目安を確認できます。';
  else if(!validDiscount||!validAmount)estimate.textContent='月額または個別割引を確認できません。設定を読み直してください。';
  else if(discount>selected.monthly_fee)estimate.textContent='個別割引がこのコースの月額を超えるため登録できません。';
  else {
   estimate.textContent='個別割引後の月額の目安：'+yen.format(selected.monthly_fee-discount)+'円（兄弟割は月謝を発行するときに計算します。）';
   if(validMethod&&!changed)estimate.textContent+=' 登録済みの内容です。変更したときだけ保存できます。';
  }
  save.disabled=busy||inputs.hidden||!selected||!validMethod||!validAmount||!validDiscount||discount>selected.monthly_fee||!changed;
 }
 course.onchange=payment.onchange=updateEstimate;
 function lock(locked){
  busy=locked;for(const control of [athlete,search,name,amount,create,courseCheck,restoreCourse,readAgain])control.disabled=locked;
  inputs.disabled=locked;create.disabled=locked||!courseCheck.hidden;updateEstimate();refreshPrice();
 }
 async function load(){
  if(!active()||busy)return;
  retry.hidden=true;readStatus.textContent='コースと在籍選手を読み込んでいます…';
  const n=++generation;lock(true);
  try{
   const rows=await api.catalog();
   if(!live(n))return;
   courses=rows.courses;athletes=rows.athletes;syncCourses();syncPriceCourses();syncAthletes();
   panels.hidden=false;
   readStatus.textContent=courses.length?'':'最初に月謝コースを追加してください。';
  }catch{
   if(!live(n))return;
   readStatus.textContent='一覧を読み込めませんでした。通信やチームでの権限を確認してください。';retry.hidden=false;
  }finally{if(live(n))lock(false);}
 }
 retry.onclick=load;
 function added(item){
  if(!match(item,courseDraft))throw Error();
  if(!courses.some(c=>c.id===item.id))courses.push(item);
  syncCourses();if(!priceAttempt)syncPriceCourses();createStatus.textContent='「'+item.name+'」を追加しました。兄弟割にも使う場合は、設定を開き直してください。';readStatus.textContent='';
  name.value=amount.value='';courseDraft=null;courseCheck.hidden=true;restoreCourse.hidden=true;onChanged();
 }
 restoreCourse.onclick=()=>{
  if(!active()||busy||!courseDraft||!courseCheck.hidden)return;
  name.value=courseDraft.name;amount.value=String(courseDraft.monthly_fee);
  restoreCourse.hidden=true;
  createStatus.textContent='前回の入力に戻しました。登録はまだ行っていません。';
  create.focus();
 };
 createForm.onsubmit=async event=>{
  event.preventDefault();if(!active()||busy||!courseCheck.hidden)return;
  const title=name.value.trim(),price=amount.value.normalize('NFKC').trim();
  if(courseDraft&&(courseDraft.name!==title||courseDraft.monthly_fee!==Number(price))){
   createStatus.textContent='前回の登録と内容が違います。「前回の入力に戻す」を押すと、同じ内容で再試行できます。';
   restoreCourse.hidden=false;return;
  }
  if(!title||!/^\d{1,10}$/.test(price)||Number(price)>2147483647){
   createStatus.textContent='コース名と、0円以上の整数の月額を入力してください。';return;
  }

  if(!courseDraft)courseDraft={id:globalThis.crypto.randomUUID(),name:title,monthly_fee:Number(price)};
  restoreCourse.hidden=true;
  const n=generation;lock(true);createStatus.textContent='コースを登録しています…';
  try{
   const item=await api.create(courseDraft);
   if(live(n))added(item);
  }catch(e){
   if(!live(n))return;
   if(e?.code==='PGRST202'||e?.isAccessError||e?.code==='22023'||e?.code==='PT409'){
    courseDraft=null;courseCheck.hidden=true;
    createStatus.textContent=e?.code==='PT409'?'同じ名前のコースがあるか、他の人が更新しました。一覧を開き直してください。':
      'この環境ではコースを追加できません。権限と入力内容を確認してください。';
   }else{
    createStatus.textContent='登録結果を確認できませんでした。再登録せず、まず結果を確認してください。';
    courseCheck.hidden=false;onChanged();
   }
  }finally{if(live(n))lock(false);}
 };
 courseCheck.onclick=async()=>{
  if(!active()||busy||!courseDraft)return;
  const n=generation;lock(true);
  try{
   const rows=await api.catalog();if(!live(n))return;
   const item=rows.courses.find(c=>c.id===courseDraft.id);
   if(item&&match(item,courseDraft)){added(item);return;}
   if(item)throw Error();
   createStatus.textContent='登録済みのコースは見つかりませんでした。同じ内容で再試行できます。';
   courseCheck.hidden=true;
  }catch{if(live(n))createStatus.textContent='登録結果を読み込めませんでした。通信を確認してもう一度お試しください。';}
  finally{if(live(n))lock(false);}
 };
 const courseLabels={weekly:'週1',free:'フリーコース'},ageLabels={elementary:'小学生',secondary_plus:'中学生以上'};
 async function getPreference(id){
  if(typeof api.readPreference!=='function')return undefined;
  try{
   const data=await api.readPreference(id);
   if(data===null)return null;
   if(!data||!Object.hasOwn(courseLabels,data.course)||(data.age_band!==null&&!Object.hasOwn(ageLabels,data.age_band)))return undefined;
   return {course:data.course,age_band:data.age_band};
  }catch{return undefined;}
 }
 function showPreference(value){
  beforePreference=value;
  preference.textContent=value===undefined?'選手・保護者の共有設定：取得できません。':
   value===null?'選手・保護者の共有設定：まだ登録されていません。':
   '選手・保護者の共有設定：'+(ageLabels[value.age_band]||'対象区分未設定')+'・'+courseLabels[value.course];
 }
 function showEnrollment(data){
  before=data;
  syncCourses(data?.course_id||'');payment.value=data?.payment_method||'';
  statusInfo.textContent=!data?'この選手の設定はまだありません。':
    data.discount_amount?'現在の個別割引 '+yen.format(data.discount_amount)+'円は変更しません。':'登録済みの設定です。';
  if(data&&!course.value)statusInfo.textContent+=' 現在のコースは一覧にないため、新しいコースを選び直してください。';
  inputs.hidden=false;updateEstimate();
 }
 async function enrollment(recovering=false){
  if(!active()||busy)return;
  let nextFocus;
  inputs.hidden=true;readAgain.hidden=true;beforePreference=undefined;preference.textContent='';
  const id=athlete.value,n=++generation;
  if(!id){status.textContent='';requested=null;return;}
  lock(true);status.textContent='選手の設定を読み込んでいます…';
  try{
   const [data,pref]=await Promise.all([api.read(id),getPreference(id)]);if(!live(n))return;
   showPreference(pref);showEnrollment(data);
   status.textContent=requested?.id===id&&data?.course_id===requested.course&&data?.payment_method===requested.payment?
    '指定したコースと支払い方法が保存されていることを確認しました。':
    requested?.id===id?(data?'指定した内容とは違う設定が登録されています。表示された設定を確認してください。':
      'この選手の月謝設定はまだ保存されていません。コースと支払い方法を選び直してください。'):'';
   if(recovering)nextFocus=course;
   requested=null;
  }catch(e){
   if(!live(n))return;
   status.textContent=e?.code==='PGRST202'?'この環境では選手への月謝コースの割り当てはまだ使えません。':'設定を読み込めませんでした。通信や権限を確認してください。';
   readAgain.hidden=false;if(recovering)nextFocus=readAgain;
  }finally{if(live(n)){lock(false);if(nextFocus&&doc.activeElement===doc.body)nextFocus.focus();}}
 }
 athlete.onchange=()=>{requested=null;syncAthletes();enrollment();};
 readAgain.onclick=()=>enrollment(true);
 form.onsubmit=async event=>{
  event.preventDefault();if(!active()||busy||inputs.hidden||save.disabled||!athlete.value||!course.value||!payment.value)return;
  const id=athlete.value,c=course.value,p=payment.value,n=generation;
  const selected=courses.find(entry=>entry.id===c);
  if(!selected)return;
  if(before?.discount_amount>selected.monthly_fee){status.textContent='このコースの月額は現在の個別割引より低いため、選べません。';return;}
  lock(true);status.textContent='保存しています…';
  try{
   if(beforePreference!==undefined){
    const fresh=await getPreference(id);if(!live(n))return;
    if(fresh===undefined||JSON.stringify(fresh)!==JSON.stringify(beforePreference)){
     inputs.hidden=true;readAgain.hidden=false;
     status.textContent=fresh===undefined?'共有設定を読み直せなかったため、今回の割り当ては保存していません。':'選手・保護者の通い方が変わっています。設定を読み直してからコースを選んでください。';
     return;
    }
   }
   const data=await api.save(id,c,p,before);if(!live(n))return;
   if(data?.course_id!==c||data?.payment_method!==p)throw Error();
   showEnrollment(data);status.textContent='月謝コースと支払い方法を保存しました。';onChanged();
  }catch(e){
   if(!live(n))return;
   if(e?.code==='PT409'||e?.isAccessError||e?.code==='PGRST202'||e?.code==='22023'){
    inputs.hidden=true;readAgain.hidden=false;
    status.textContent=e?.code==='PT409'?'別の操作で設定が変わりました。読み直してから選び直してください。':
      '保存できませんでした。チームでの権限やコース・選手の在籍状況を確認してください。';
   }else{
    requested={id,course:c,payment:p};inputs.hidden=true;readAgain.hidden=false;
    status.textContent='保存結果を確認できませんでした。再保存する前に結果を確認してください。';onChanged();
   }
  }finally{if(live(n)){lock(false);if(!readAgain.hidden&&doc.activeElement===doc.body)readAgain.focus();}}
 };
 load();
}
