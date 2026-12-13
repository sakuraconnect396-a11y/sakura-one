import {canViewReflection} from './reflection-access-052.mjs';
export function mountReflectionDetail(root,{actor,record,preference}){
 const doc=root.ownerDocument;const panel=doc.createElement('section');root.replaceChildren(panel);
 if(!canViewReflection(actor,record,preference)){panel.textContent='閲覧できる振り返りはありません。';return ()=>panel.remove();}
 const title=doc.createElement('h3');title.textContent='振り返り';panel.append(title);
 for(const field of record.snapshot?.fields??[]){
 if(field.mode==='hidden')continue;
 const label=doc.createElement('h4'),answer=doc.createElement('p');label.textContent=field.label;answer.textContent=String(Object.hasOwn(record.answers??{},field.id)?record.answers[field.id]:'未入力');answer.style.whiteSpace='pre-wrap';panel.append(label,answer);
 }
 return ()=>panel.remove();
}