"""Patch exact verified Beta231 or Beta232/233/234 HTML (unpublished candidate) for safe read-only diary deletion reconciliation."""
from pathlib import Path
import hashlib,sys
src,dst=map(Path,sys.argv[1:3])
b=src.read_bytes()
assert hashlib.sha256(b).hexdigest() in {'45a5f50c79bfb2f91dd06e8582d2b11b9a977b6df2865ee5e334aaa4f21d0790','c84a5bc34efd02c5f01a120ab10846b76970d650bf980250d2b187c5ed3c83b1','c779b00a2733e466310799306154ad1b7c9b4b3224003dab480139e9cd55806c','595bb1675a322ced82324e6ea29b54ef91991b013735c79c03372a87f25d0773'}
s=b.decode()
def replace(old,new):
 global s
 assert s.count(old)==1,old
 s=s.replace(old,new)
replace("""function deleteLogButton92(team,athlete,row,current,done,busy=()=>{}){
 const out=scheduleElement037('span'),msg=scheduleElement037('span');
 msg.setAttribute('role','status');
 out.className='delete93';
 const button=scheduleButton037('日誌を削除',async()=>{
  if(!current()||button.disabled||!button.isConnected)return;
  if(!confirm([athlete.name+' ／ '+row.log_date+' ／ '+sessionTitle93(row,0,1),row.detail.slice(0,120),'この日誌1件と付随する集計値を削除します。元に戻せません。'].join('\\n')))return;
  button.disabled=true;busy(true);let deleted=false;
  try{
   const result=await rowWrite039('training_logs',{team_id:'eq.'+team,athlete_id:'eq.'+athlete.id,id:'eq.'+row.id,log_date:'eq.'+row.log_date,select:'id'},null,'DELETE');
   if(!current())return;
   if(result?.length!==1||result[0].id!==row.id)throw Error();
   deleted=true;
  }catch{if(current())msg.textContent='削除を確認できませんでした。再読み込みして確認してください。';}
  finally{busy(false);}
  if(deleted){refreshLogs92();done();}
 });
 out.append(button,msg);return out;
}""","""function deleteLogButton92(team,athlete,row,current,done,busy=()=>{},onUncertain=()=>{}){
 const out=scheduleElement037('span'),msg=scheduleElement037('span');
 msg.setAttribute('role','status');
 out.className='delete93';
 const visible232=()=>current()&&out.isConnected;
 let checking232=false;
 const check232=scheduleButton037('削除状況を確認する',async()=>{
  if(!visible232()||!out.dataset.deleteUncertain232||checking232)return;
  checking232=true;check232.disabled=refresh232.disabled=true;busy(true);
  msg.textContent='現在の日誌を確認中…';
  try{
   const rows=await request('/rest/v1/training_logs?'+new URLSearchParams({id:'eq.'+row.id,team_id:'eq.'+team,athlete_id:'eq.'+athlete.id,select:'id,team_id,athlete_id,log_date',limit:'2'}));
   if(!visible232())return;
   if(!Array.isArray(rows)||rows.length>1)throw Error();
   if(!rows.length){msg.textContent='現在表示できる日誌が見つかりません。削除済みか、閲覧できない状態です。最新の日誌を再取得してください。';return;}
   const latest=rows[0];
   if(!latest||latest.id!==row.id||latest.team_id!==team||latest.athlete_id!==athlete.id||typeof latest.log_date!=='string'||!/^\\d{4}-\\d{2}-\\d{2}$/.test(latest.log_date)||!Number.isFinite(Date.parse(latest.log_date+'T00:00:00Z'))||new Date(latest.log_date+'T00:00:00Z').toISOString().slice(0,10)!==latest.log_date)throw Error();
   msg.textContent='日誌は現在も表示できます（'+familyDateLabelV1(latest.log_date)+'）。最新の日誌を再取得し、内容を確認してください。';
  }catch{if(visible232())msg.textContent='現在の日誌を確認できませんでした。通信や所属を確認し、再度確認してください。';}
  finally{checking232=false;check232.disabled=refresh232.disabled=false;busy(false);}
 });
 check232.className='soft';check232.hidden=true;
 const refresh232=scheduleButton037('確認して一覧を更新',()=>{
  if(!visible232()||!out.dataset.deleteUncertain232||checking232)return;
  if(out.closest('form.diary-history-edit-v1')&&!confirm('編集内容を閉じて、最新の日誌を読み直します。入力中の内容は消えます。よろしいですか？'))return;
  refresh232.disabled=check232.disabled=true;refreshLogs92();done();
 });
 refresh232.className='soft';refresh232.hidden=true;
 const button=scheduleButton037('日誌を削除',async()=>{
  if(!visible232()||button.disabled||out.dataset.deleteUncertain232)return;
  if(!confirm([athlete.name+' ／ '+row.log_date+' ／ '+sessionTitle93(row,0,1),row.detail.slice(0,120),'この日誌1件と付随する集計値を削除します。元に戻せません。'].join('\\n')))return;
  button.disabled=true;busy(true);let deleted=false;
  try{
   const result=await rowWrite039('training_logs',{team_id:'eq.'+team,athlete_id:'eq.'+athlete.id,id:'eq.'+row.id,log_date:'eq.'+row.log_date,select:'id'},null,'DELETE');
   if(!current())return;
   if(!Array.isArray(result)||result.length!==1||result[0]?.id!==row.id)throw Error();
   deleted=true;
  }catch{
   if(visible232()){
    out.dataset.deleteUncertain232='true';onUncertain();
    msg.textContent='削除を確認できませんでした。再度削除せず、削除状況を確認してください。';
    check232.hidden=refresh232.hidden=false;
   }
  }finally{busy(false);}
  if(deleted){refreshLogs92();done();}
 });
 out.append(button,msg,check232,refresh232);return out;
}""")
replace("if(!historyCurrent()||historyBusy||deleting||editOpen())return;\n            edit.disabled=true;","if(!historyCurrent()||historyBusy||deleting||editOpen()||remove.dataset.deleteUncertain232)return;\n            edit.disabled=true;")
replace("if(checking231)return;\n              if(uncertain231","if(checking231||deleting)return;\n              if(uncertain231")
replace("item.append(remove);form.remove();edit.disabled=false;\n              if(uncertain231)","item.append(remove);form.remove();edit.disabled=!!remove.dataset.deleteUncertain232;\n              if(uncertain231)")
replace("if(metricsLoading182||metricsLoaded182||uncertain231||!current()||!form.isConnected)return;","if(metricsLoading182||metricsLoaded182||uncertain231||remove.dataset.deleteUncertain232||!current()||!form.isConnected)return;")
replace("metricsLoaded182=true;metricRetry182.status.hidden=metricRetry182.button.hidden=true;save.disabled=false;","metricsLoaded182=true;metricRetry182.status.hidden=metricRetry182.button.hidden=true;save.disabled=!!remove.dataset.deleteUncertain232;")
replace("metricRetry182.button.hidden=false;save.disabled=!!e.isAccessError;","metricRetry182.button.hidden=false;save.disabled=!!e.isAccessError||!!remove.dataset.deleteUncertain232;")
replace("ev.preventDefault();if(!current()||!form.isConnected||deleting||metricsLoading182||uncertain231||save.disabled)return;","ev.preventDefault();if(!current()||!form.isConnected||deleting||metricsLoading182||uncertain231||remove.dataset.deleteUncertain232||save.disabled)return;")
replace("},value=>{deleting=ownDeleting=value;syncHistoryActions();});\n          item.append(edit,remove);","},value=>{deleting=ownDeleting=value;syncHistoryActions();},()=>{edit.disabled=true;const form=item.querySelector('form.diary-history-edit-v1');if(form){form.querySelector('button[type=submit]').disabled=true;}});\n          item.append(edit,remove);")
# Styled like the existing pink secondary actions, no layout changes elsewhere.
replace(".diary-receipt231[hidden]{display:none}",".diary-receipt231[hidden]{display:none}\\n.delete93[data-delete-uncertain232] button{min-height:44px}\\n.delete93[data-delete-uncertain232] [role=status]{display:block;overflow-wrap:anywhere;margin:.4rem 0}")
assert len(sys.argv)==3, 'Candidate only; no release-number changes.'
dst.write_text(s)
print(hashlib.sha256(dst.read_bytes()).hexdigest())
