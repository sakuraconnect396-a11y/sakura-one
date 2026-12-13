export function mountReflectionForm(root,{editor,template}){
 const doc=root.ownerDocument;
 const form=doc.createElement('form'), message=doc.createElement('p');
 message.setAttribute('role','status');
 const controls=[];
 for(const field of template.fields.filter(f=>f.mode!=='hidden')){
  const label=doc.createElement('label');label.textContent=field.label+(field.mode==='required'?'（必須）':'');
  const input=doc.createElement(field.type==='rating'?'select':'textarea');
  if(field.type==='rating')for(const value of ['',1,2,3,4,5]){const option=doc.createElement('option');option.value=String(value);option.textContent=value===''?'未選択':String(value);input.append(option);}
  else input.maxLength=10000;
  input.value=editor.snapshot().answers[field.id]??'';
  input.addEventListener('input',()=>editor.setAnswer(field.id,field.type==='rating'?(input.value===''?null:Number(input.value)):input.value));
  label.append(input);form.append(label);controls.push(input);
 }
 const buttons=[false,true].map(submit=>{const b=doc.createElement('button');b.type='button';b.textContent=submit?'提出する':'下書き保存';b.addEventListener('click',async()=>{
 if(editor.snapshot().busy||editor.snapshot().submitted)return;
 controls.concat(buttons).forEach(x=>x.disabled=true);
 try{const result=await editor.save(submit);message.textContent=result.ok?(submit?'提出しました':'下書きを保存しました'):'入力内容を確認してください';}
 catch{message.textContent='保存できませんでした。入力内容を保持しています。';}
 finally{controls.concat(buttons).forEach(x=>x.disabled=editor.snapshot().submitted);}
 });form.append(b);return b;});
 form.addEventListener('submit',e=>e.preventDefault());
 form.append(message);root.replaceChildren(form);
 controls.concat(buttons).forEach(x=>x.disabled=editor.snapshot().submitted);
 return ()=>form.remove();
}
