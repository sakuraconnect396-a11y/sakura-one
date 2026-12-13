import {normalizePrivacy} from './reflection-privacy-052.mjs';
export function mountReflectionPrivacy(root,{initial={},onSave}){
 const doc=root.ownerDocument,form=doc.createElement('form'),status=doc.createElement('p');
 const values=normalizePrivacy(initial),controls=[];
 status.setAttribute('role','status');
 for(const [key,name] of Object.entries({monthly:'月間',annual:'年間',competition:'大会',camp:'合宿'})){
 const label=doc.createElement('label'),input=doc.createElement('input');
 input.type='checkbox';input.checked=values[key];input.addEventListener('change',()=>values[key]=input.checked);
 label.append(input,name+'振り返りを保護者に共有');form.append(label);controls.push(input);
 }
 const save=doc.createElement('button');save.type='submit';save.textContent='共有設定を保存';controls.push(save);
 let busy=false;
 form.addEventListener('submit',async e=>{e.preventDefault();if(busy)return;busy=true;controls.forEach(c=>c.disabled=true);
 try{await onSave(normalizePrivacy(values));status.textContent='共有設定を保存しました。';}
 catch{status.textContent='保存できませんでした。再試行してください。';}
 finally{busy=false;controls.forEach(c=>c.disabled=false);}
 });
 form.append(save,status);root.replaceChildren(form);return ()=>form.remove();
}
