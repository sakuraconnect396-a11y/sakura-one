import {reflectionDashboard} from './reflection-dashboard-052.mjs';
export function mountReflectionDashboard(root,{data,sites=[],onOpen}){
 const doc=root.ownerDocument;
 const panel=doc.createElement('section');
 const site=doc.createElement('select'),status=doc.createElement('select');
 function option(select,value,label){const o=doc.createElement('option');o.value=value;o.textContent=label;select.append(o);}
 option(site,'','全拠点');for(const s of sites)option(site,s.id,s.name);
 for(const [v,l] of [['all','全員'],['submitted','提出済み'],['pending','未提出']])option(status,v,l);
 site.setAttribute('aria-label','拠点');status.setAttribute('aria-label','提出状況');
 const summary=doc.createElement('p'),list=doc.createElement('ul');
 summary.setAttribute('role','status');
 function render(){
 list.replaceChildren();
 try{
 const result=reflectionDashboard({...data,siteId:site.value||null,status:status.value});
 summary.textContent='対象 '+result.total+'名 / 提出済み '+result.submitted+'名 / 未提出 '+result.pending+'名';
 for(const row of result.rows){
 const li=doc.createElement('li');li.textContent=(row.name??'選手')+'：'+(row.status==='submitted'?'提出済み':'未提出');
 if(row.recordId&&typeof onOpen==='function'){const b=doc.createElement('button');b.type='button';b.textContent='詳細';b.addEventListener('click',()=>onOpen(row.recordId));li.append(b);}
 list.append(li);
 }
 }catch{summary.textContent='提出状況を取得できませんでした。';}
 }
 site.addEventListener('change',render);status.addEventListener('change',render);
 panel.append(site,status,summary,list);root.replaceChildren(panel);render();
 return ()=>panel.remove();
}
