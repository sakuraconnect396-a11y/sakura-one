import {summaryLabels,summaryMetrics} from './reflection-summary-settings-052.mjs';
import {prepareTeamReflectionSettings} from './reflection-team-settings-052.mjs';
export function mountReflectionSettings(root,{initial,onSave,onDirty=()=>{}}){
 const doc=root.ownerDocument;let state=prepareTeamReflectionSettings(initial),busy=false;
 const panel=doc.createElement('section'),message=doc.createElement('p');message.setAttribute('role','status');
 function render(changed=true){
 const top=doc.createElement('p');top.setAttribute('role','status');
 function status(text){top.textContent=text;message.textContent=text;}
 function dirty(){onDirty(true);status('未保存の変更があります。「更新」を押してください。');}
 if(changed)dirty();
 const form=doc.createElement('form');
 function toggle(label,key){const l=doc.createElement('label'),i=doc.createElement('input');i.type='checkbox';i.checked=state[key];i.addEventListener('change',()=>state[key]=i.checked);l.append(i,label);form.append(l);}
 function button(label,action){const b=doc.createElement('button');b.type='button';b.textContent=label;b.addEventListener('click',action);return b;}
 toggle('振り返りを利用する','enabled');
 const modeLabel=doc.createElement('label'),mode=doc.createElement('select'),hint=doc.createElement('p');
 modeLabel.textContent='運用方法';mode.setAttribute('aria-label','運用方法');
 for(const [value,text] of [['submission','提出あり'],['memo','メモのみ（提出なし）']]){
  const o=doc.createElement('option');o.value=value;o.textContent=text;mode.append(o);
 }
 mode.value=state.submissionMode;
 modeLabel.append(mode);form.append(modeLabel,hint);
 const refreshHint=()=>hint.textContent=mode.value==='memo'
  ? '保存したメモは担当コーチが読めます。提出状況には含まれず、保護者には共有されません。'
  : '提出するまでは選手本人にだけ表示されます。';
 mode.onchange=()=>{state.submissionMode=mode.value;refreshHint();};refreshHint();
 toggle('コーチコメントを利用する','feedbackEnabled');
 const stats=doc.createElement('fieldset'),legend=doc.createElement('legend');legend.textContent='選手に表示する自動集計';
 stats.append(legend);
 for(const key of summaryMetrics){
  const label=doc.createElement('label'),input=doc.createElement('input');
  input.type='checkbox';input.checked=state.summaryMetrics.includes(key);
  label.append(input,summaryLabels[key]);stats.append(label);
  input.onchange=()=>{state.summaryMetrics=input.checked?[...state.summaryMetrics,key]:state.summaryMetrics.filter(x=>x!==key);};
 }
 form.append(stats,button('振り返り設定を更新',save),top);
 form.addEventListener('input',dirty);
 form.addEventListener('change',dirty);
 state.fields.forEach((f,index)=>{
 const row=doc.createElement('div'),name=doc.createElement('input');name.value=f.label;name.maxLength=120;name.setAttribute('aria-label','項目名');name.addEventListener('input',()=>f.label=name.value);row.append(name);
 for(const [key,choices] of [['mode',[['optional','任意'],['required','必須'],['hidden','非表示']]],['type',[['text','自由記述'],['rating','5段階評価']]]]){
 const s=doc.createElement('select');s.setAttribute('aria-label',key==='mode'?'入力条件':'入力形式');for(const [v,l] of choices){const o=doc.createElement('option');o.value=v;o.textContent=l;s.append(o);}s.value=f[key];s.addEventListener('change',()=>f[key]=s.value);row.append(s);}
 for(const [label,delta] of [['上へ',-1],['下へ',1]]){const b=button(label,()=>{const j=index+delta;[state.fields[index],state.fields[j]]=[state.fields[j],state.fields[index]];render();});b.disabled=index+delta<0||index+delta>=state.fields.length;row.append(b);}
 row.append(button('削除',()=>{state.fields.splice(index,1);render();}));form.append(row);
 });
 form.append(button('項目追加',()=>{state.fields.push({id:doc.defaultView.crypto.randomUUID(),label:'',type:'text',mode:'optional'});render();}));
 async function save(){
  if(busy)return;
  let payload;
  try{payload=prepareTeamReflectionSettings(state);}
  catch{status('項目名を入力してから更新してください。');return;}
  busy=true;
  const controls=[...form.querySelectorAll('input,select,button')];
  const disabled=controls.map(c=>c.disabled);
  controls.forEach(c=>c.disabled=true);
  status('更新中…');
  try{
   await onSave(payload);
   onDirty(false);status('振り返り設定を更新しました。');
  }catch(error){
   onDirty(true);
   status(error?.code==='40001'?'別の画面で更新されました。内容を控えてから開き直してください。':'更新を確認できませんでした。選択内容を残しています。通信を確認して再度お試しください。');
  }finally{
   busy=false;controls.forEach((c,i)=>c.disabled=disabled[i]);
  }
 }
 form.append(button('設定を更新',save));
 form.addEventListener('submit',e=>{e.preventDefault();void save();});
 panel.replaceChildren(form,message);
 }
 root.replaceChildren(panel);render(false);return ()=>panel.remove();
}
