"""Exact beta301: retain an unsubmitted competition entry only in its login/athlete scope."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html';assert hashlib.sha256(p.read_bytes()).hexdigest()=='e077689ca87078efdc5f110c0b727859db59b606298aabd6df0bb787edd7a082'
x=p.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a,x.count(a))
 x=x.replace(a,b)
rep('competitionPending66.clear();','competitionPending66.clear();competitionDraft302.clear();')
rep('const competitionPending66=new Map();','const competitionPending66=new Map(),competitionDraft302=new Map();')
rep(""" const fields=[date,name,eventChoice,event,unit,value,wind,official,note];
 form.append(save,verify,status);""",""" const fields=[date,name,eventChoice,event,unit,value,wind,official,note];
 const clearDraft302=scheduleElement037('button','未登録の入力をクリア');clearDraft302.type='button';clearDraft302.className='soft';clearDraft302.style.minHeight='44px';clearDraft302.hidden=true;
 form.append(save,verify,clearDraft302,status);""")
rep(""" const scope=JSON.stringify([team,athlete,coach]);
 let attempt=competitionPending66.get(scope),pending=attempt?.payload??null,phase=pending?'check':'edit',busy=false;
 entryPanel.open=Boolean(pending);if(pending)entryHeading.textContent='登録状況を確認する必要があります';
 const active=()=>current()&&form.isConnected;""",""" const scope=JSON.stringify([team,athlete,coach]),draftScope302=JSON.stringify([uid,team,athlete,coach]);
 let attempt=competitionPending66.get(scope),pending=attempt?.payload??null,phase=pending?'check':'edit',busy=false;
 const snapshot302=()=>fields.map(field=>field.value);
 let clean302=snapshot302();
 const draft302=competitionDraft302.get(draftScope302);
 entryPanel.open=Boolean(pending||draft302);if(pending)entryHeading.textContent='登録状況を確認する必要があります';
 const active=()=>current()&&form.isConnected;
 function rememberDraft302(){
  if(!active()||phase!=='edit'||competitionPending66.has(scope))return;
  const values=snapshot302(),dirty=values.some((v,i)=>v!==clean302[i]);
  if(dirty)competitionDraft302.set(draftScope302,values);else competitionDraft302.delete(draftScope302);
  clearDraft302.hidden=!dirty;
  entryHeading.textContent=(pb?'自己ベストを入力':'新しい競技記録を登録')+(dirty?'（入力途中）':'');
 }
 function resetDraft302(){
  competitionDraft302.delete(draftScope302);form.reset();date.value=trainingToday039();date.max=date.value;unit.onchange();eventHint191.textContent='選ぶと種目名と記録の種類が自動で入ります。';clean302=snapshot302();clearDraft302.hidden=true;
 }
 form.addEventListener('input',rememberDraft302);form.addEventListener('change',rememberDraft302);
 clearDraft302.onclick=()=>{
  if(!active()||busy||phase!=='edit'||competitionPending66.has(scope)||!confirm('未登録の入力をクリアしますか？'))return;
  resetDraft302();status.textContent='未登録の入力をクリアしました。';draw();
 };
 if(!pending&&draft302){
  fields.forEach((field,i)=>field.value=draft302[i]??'');unit.onchange();
  const canonical=resultEventName191(event.value),kind=resultEventUnit191(canonical);
  if(kind)eventHint191.textContent='種目：'+canonical+' ／ '+({seconds:'タイム',meters:'距離・高さ',points:'得点'}[kind]);
  else if(event.value)eventHint191.textContent='一覧にない種目は正式名称を入力し、記録の種類を選んでください。';
  status.textContent='未登録の入力を復元しました。まだ保存していません。';
 }""")
rep("""  entryHeading.textContent=waiting?'競技記録を登録中…':phase==='check'?'登録状況を確認する必要があります':phase==='retry'?'登録状況を再確認できます':pb?'自己ベストを入力':'新しい競技記録を登録';
  verify.hidden=phase==='edit';verify.disabled=waiting;""","""  const hasDraft302=competitionDraft302.has(draftScope302);
  entryHeading.textContent=waiting?'競技記録を登録中…':phase==='check'?'登録状況を確認する必要があります':phase==='retry'?'登録状況を再確認できます':(pb?'自己ベストを入力':'新しい競技記録を登録')+(hasDraft302?'（入力途中）':'');
  clearDraft302.hidden=waiting||phase!=='edit'||!hasDraft302;clearDraft302.disabled=waiting||phase!=='edit';
  verify.hidden=phase==='edit';verify.disabled=waiting;""")
rep("""  forget();pending=null;phase='edit';form.reset();date.value=trainingToday039();date.max=date.value;unit.onchange();eventHint191.textContent='選ぶと種目名と記録の種類が自動で入ります。';""","""  forget();pending=null;phase='edit';resetDraft302();""")
rep("""   const names191=profileEventNames157(event.value);""","""   rememberDraft302();
   const names191=profileEventNames157(event.value);""")
rep("""    forget();pending=null;phase='edit';
    status.textContent='重複防止のため新しく登録されませんでした。既存の記録を確認するか、入力を見直してください。';""","""    forget();pending=null;phase='edit';rememberDraft302();
    status.textContent='重複防止のため新しく登録されませんでした。既存の記録を確認するか、入力を見直してください。';""")
rep('更新301','更新302')
p.write_text(x)
