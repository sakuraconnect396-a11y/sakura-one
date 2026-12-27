 // Joint practice opens the picker immediately below its checkbox.
 const control=toggle.parentElement,heading=el('strong','合同練習の対象（複数選択）');
 root.prepend(heading);
 let wasJoint=false,autoOpened=false,previousSite='';
 function jointMode(){
  const joint=kind.select.value==='joint';
  heading.hidden=!joint;
  control.style.display=joint?'none':'flex';
  if(joint===wasJoint)return;
  wasJoint=joint;
  if(joint){
   form.querySelector('.kinds112').after(root);
   autoOpened=!toggle.checked;
   if(autoOpened){
    previousSite=venue.select.value;
    toggle.checked=true;
    void toggle.onchange();
   }
  }else{
   venue.wrap.before(root);
   if(autoOpened&&!toggle.disabled){
    toggle.checked=false;
    void toggle.onchange();
    venue.select.value=previousSite;
   }
  }
 }
 kind.select.addEventListener('change',jointMode);
 jointMode();
 const fixed=el('input'),until=el('input'),fixedBox=el('div'),limit=el('label','固定する最終日'),hint=el('small');
 fixed.type='checkbox';until.type='date';limit.append(until);
 check(fixedBox,'毎週固定',fixed);
 fixedBox.append(limit,hint);save.before(fixedBox);
 function showFixed(){
  fixedBox.hidden=!toggle.checked;
  const active=toggle.checked&&fixed.checked;
  limit.hidden=until.disabled=hint.hidden=!active;
  until.required=active;
  if(!active)return;
  const start=form.elements.start.value;
  if(!start)return;
  until.min=dates120.add(start,7);until.max=dates120.add(start,365);
  const weekday='日月火水木金土'[dates120.dow(start)];
  const count=until.value&&until.validity.valid?dates120.repeat(start,until.value,'weekly',[dates120.dow(start)]).length:0;
  hint.textContent='毎週'+weekday+'曜日'+(count?'・全'+count+'回':'')+'。祝日・休業日も含みます。';
 }
 fixed.onchange=until.oninput=showFixed;
 form.elements.start.addEventListener('input',showFixed);
 toggle.addEventListener('change',showFixed);
 kind.select.addEventListener('change',showFixed);
 showFixed();
 function targetDates(data){
  if(!fixed.checked)return [data.event_date];
  if(data.event_date!==data.end_date){feedback.textContent='毎週固定では終了日を空欄か開始日と同じ日にしてください。';return []}
  if(!until.value||!until.validity.valid){feedback.textContent='翌週から1年以内の最終日を選択してください。';return []}
  return dates120.repeat(data.event_date,until.value,'weekly',[dates120.dow(data.event_date)]);
 }
