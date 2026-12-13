import {canViewReflection} from './reflection-access-052.mjs';
export function mountReflectionDetail(root,{actor,record,actions}){
 const doc=root.ownerDocument;const panel=doc.createElement('section');root.replaceChildren(panel);
 if(!canViewReflection(actor,record)){panel.textContent='閲覧できる振り返りはありません。';return ()=>panel.remove();}
 const title=doc.createElement('h3');title.textContent='振り返り';panel.append(title);
 for(const field of record.snapshot?.fields??[]){
 if(field.mode==='hidden')continue;
 const label=doc.createElement('h4'),answer=doc.createElement('p');label.textContent=field.label;answer.textContent=String(Object.hasOwn(record.answers??{},field.id)?record.answers[field.id]:'未入力');answer.style.whiteSpace='pre-wrap';panel.append(label,answer);
 }
 if(actor.role==='athlete'&&record.status==='submitted'&&actions){
 let shared=record.parentShared===true,revision=record.revision;
 const button=doc.createElement('button'),message=doc.createElement('p');button.type='button';message.setAttribute('role','status');
 const render=()=>button.textContent=shared?'保護者への共有を解除する':'保護者への共有を許可する';render();
 button.addEventListener('click',async()=>{if(button.disabled)return;button.disabled=true;let refresh=false;
 try{const next=await actions.setParentSharing({teamId:record.teamId,athleteId:record.athleteId,recordId:record.id},!shared,revision);
 if(!Number.isSafeInteger(next)||next<=revision){refresh=true;message.textContent='最新の共有状態を再取得してください。';return;}
 revision=next;shared=!shared;render();message.textContent=shared?'共有を許可しました。':'共有を解除しました。';
 }catch{refresh=true;message.textContent='共有状態を確認できません。再読み込みしてください。';}finally{button.disabled=refresh;}
 });panel.append(button,message);
 }
 return ()=>panel.remove();
}
