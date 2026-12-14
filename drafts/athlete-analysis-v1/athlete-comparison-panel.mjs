import {athleteComparison} from './athlete-comparison.mjs';
export function mountAthleteComparison(root,{athletes,allowedIds,endDate}){
 const el=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
 const date=el('input');date.type='date';date.value=endDate;date.setAttribute('aria-label','週間比較の終了日');
 const output=el('section');output.setAttribute('aria-live','polite');
 const fmt=v=>v==null?'未確定':v.toFixed(1);
 function render(){output.replaceChildren();try{
 const rows=athleteComparison(athletes,date.value,allowedIds);
 if(!rows.length){output.append(el('p','比較対象の選手がいません。'));return;}
 const table=el('table'),head=el('thead'),hr=el('tr'),body=el('tbody');
 for(const label of ['選手','距離(km)','負荷','平均RPE','本人基準比','負荷の傾向','記録日数']){const th=el('th',label);th.scope='col';hr.append(th);}head.append(hr);
 for(const r of rows){const tr=el('tr'),name=athletes.find(a=>a.id===r.id)?.label??r.id;
 const ratio=r.changePct===null?'比較不可':fmt(100+r.changePct)+'%';
 for(const value of [name,fmt(r.distanceKm),fmt(r.load),fmt(r.rpe),ratio,r.level,r.confirmedDays+'/7'])tr.append(el('td',value));body.append(tr);}
 table.append(head,body);output.append(table,el('p','本人の過去4週間を基準とする比較です。安全性や故障リスクの判定ではありません。'));
 }catch{output.append(el('p','比較日または記録データを確認してください。'));}}
 date.addEventListener('change',render);root.replaceChildren(el('h2','選手間比較'),date,output);render();return ()=>root.replaceChildren();
}
