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

// Same-session only; callers scope this map by team and athlete and replace it on logout.
// The existing API does not offer an atomic compare-and-swap. Read comparisons prevent
// known stale edits, not concurrent updates between the last read and the write.
export function mountConfirmedReflectionPrivacy(root,{current,read,write,pending,key}){
 const doc=root.ownerDocument,names={monthly:'月間',annual:'年間',competition:'大会',camp:'合宿'},keys=Object.keys(names);
 const el=(tag,text)=>{const n=doc.createElement(tag);if(text)n.textContent=text;return n;};
 const button=(label,fn)=>{const b=el('button',label);b.type='button';b.onclick=fn;b.style.minHeight='44px';return b;};
 const note=text=>{const n=el('p',text);n.setAttribute('role','status');return n;};
 const equal=(a,b)=>!!a&&!!b&&keys.every(k=>a[k]===b[k]);
 const describe=v=>keys.map(k=>names[k]+'：'+(v[k]?'共有する':'共有しない')).join(' ／ ');
 let generation=0;
 const valid=g=>current()&&root.isConnected&&g===generation;
 async function refresh(message=''){
  const g=++generation;
  if(!valid(g))return;
  root.replaceChildren(note('共有設定を取得中…'));
  try{
   const base=await read();if(!valid(g))return;
   let entry=pending.get(key);
   if(entry?.busy){
    root.replaceChildren(note('保存処理中です。完了後に共有設定を確認してください。'),button('共有設定を読み直す',()=>refresh()));return;
   }
   if(entry?.attempted&&base._present!==false&&equal(base,entry.draft)){
    pending.delete(key);entry=null;message='現在の共有設定が選択内容と一致していることを確認しました。';
   }
   if(entry&& !entry.attempted && equal(base,entry.draft)){
    pending.delete(key);entry=null;
   }
   const saved=el('p',(base._present===false?'設定行なし（初期設定）：':'現在の共有設定：')+describe(base));
   saved.className='reflection-text052';
   if(entry&&(entry.attempted||!equal(base,entry.base))){
    const unchanged=equal(base,entry.base);
    const heading=note(unchanged?'現在の共有設定は変更前と一致しています。保持した選択を確認してから保存できます。':'別の設定が見つかりました。現在の設定を確認してください。保持した選択は自動で保存しません。');
    root.replaceChildren(saved,heading,el('p','保持した選択：'+describe(entry.draft)));
    if(unchanged)root.append(button('保持した選択を戻して編集',()=>{
     if(!valid(g)||pending.get(key)!==entry)return;
     pending.set(key,{base,draft:entry.draft,attempted:false,busy:false});void refresh();
    }));
    root.append(button('保持した選択を破棄',()=>{
     if(!valid(g)||pending.get(key)!==entry)return;
     pending.delete(key);void refresh('保持した選択を破棄しました。保存済み設定は変更していません。');
    }),button('共有設定を読み直す',()=>refresh()));
    return;
   }
   const form=el('form'),status=note(message),inputs={};
   const draft={...(entry?.draft??base)};
   for(const k of keys){
    const input=el('input'),label=el('label'),state=el('span');
    input.type='checkbox';input.checked=draft[k];inputs[k]=input;
    label.style.cssText='display:flex;align-items:center;gap:.6rem;min-height:44px;white-space:normal;';
    input.style.cssText='width:1.2em;height:1.2em;flex:0 0 auto;';
    state.textContent=names[k]+'振り返りを保護者に共有';
    label.append(input,state);form.append(label);
    input.onchange=()=>{
     if(!valid(g)||pending.get(key)?.attempted)return;draft[k]=input.checked;
     if(equal(draft,base))pending.delete(key);else pending.set(key,{base,draft:{...draft},attempted:false,busy:false});
     save.disabled=equal(draft,base);status.textContent=save.disabled?'変更はありません。':'まだ保存していません。';
    };
   }
   const save=el('button','共有設定を保存');save.type='submit';save.style.minHeight='44px';save.disabled=equal(draft,base);
   form.append(save,status);
   root.replaceChildren(saved,form,button('共有設定を読み直す',()=>refresh()));
   form.onsubmit=async event=>{
    event.preventDefault();if(!valid(g)||save.disabled||pending.get(key)?.attempted)return;
    const attempt={base,draft:{...draft},attempted:true,busy:true};
    pending.set(key,attempt);save.disabled=true;Object.values(inputs).forEach(x=>x.disabled=true);
    status.textContent='最新の設定を確認中…';
    let acknowledged=false;
    try{
     const before=await read();
     if(!valid(g)||pending.get(key)!==attempt)return;
     if(!equal(before,base)||before._present!==base._present)throw Error('Changed before saving');
     status.textContent='保存中…';
     try{acknowledged=await write(attempt.draft)===true;}catch{/* outcome unknown */}
     if(!valid(g)||pending.get(key)!==attempt)return;
     const after=await read();
     if(!valid(g)||pending.get(key)!==attempt)return;
     if(after._present===false||!equal(after,attempt.draft))throw Error('Not confirmed');
     pending.delete(key);
     await refresh(acknowledged?'共有設定を保存しました。':'現在の共有設定が選択内容と一致していることを確認しました。');
    }catch{
     if(valid(g))root.replaceChildren(note('共有設定の保存結果は未確認です。共有停止も、読み直して確認するまでは確定していません。'),button('共有設定を読み直す',()=>refresh()));
    }finally{
     if(pending.get(key)===attempt)attempt.busy=false;
    }
   };
  }catch{
   if(valid(g))root.replaceChildren(note('共有設定を取得できませんでした。現在の共有状態は不明です。'),button('共有設定を読み直す',()=>refresh()));
  }
 }
 void refresh();
 return ()=>{generation++;root.replaceChildren();};
}
