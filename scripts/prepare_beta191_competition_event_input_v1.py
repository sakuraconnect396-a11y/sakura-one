"""β190 -> 191: guided single-event result entry, conservative display grouping of known aliases."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1]);s=p.read_text()
assert hashlib.sha256(p.read_bytes()).hexdigest()=='71d2db1ee06bb546d2bfcb046b87f97e8004d435077a15c40af7a9af5aa02d68'
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:160],s.count(a))
 s=s.replace(a,b)
rep('（更新190）','（更新191）')
rep("""// Only unresolved requests in this login; never persist competition data to storage.
const competitionPending66=new Map();""","""// Reuse the verified athlete-profile event list. Only recognized spellings
// are canonicalized; distinct distances, variants and custom events stay separate.
const resultMeters191=new Set(['走幅跳','三段跳','走高跳','棒高跳','砲丸投','円盤投','ハンマー投','やり投','ジャベリックスロー','ジャベリックボール投','ソフトボール投']);
const resultPoints191=new Set(['四種競技','七種競技','八種競技','十種競技','コンバインドA','コンバインドB','三種競技','五種競技']);
function resultEventName191(value){
 const raw=String(value??'').trim(),n=raw.normalize('NFKC');
 const road=n.replace(/^(\\d+)\\s*km(競歩)?$/i,(_,d,walk)=>d+'km'+(walk||''));
 const c=canonicalProfileEvent157(road);
 return athleteEventKnown157.has(c)?c:raw;
}
function resultEventUnit191(name){
 if(!athleteEventKnown157.has(name))return null;
 return resultMeters191.has(name)?'meters':resultPoints191.has(name)?'points':'seconds';
}
function resultEventGroup191(value,unit){
 const raw=String(value??'').trim(),name=resultEventName191(raw);
 return resultEventUnit191(name)===unit?name:raw;
}
// Only unresolved requests in this login; never persist competition data to storage.
const competitionPending66=new Map();""")
rep("const event=field('event','種目（例：1500m、走幅跳、砲丸投、八種競技）');event.maxLength=60;", """const event=field('event','種目（一覧にない場合は入力）');event.maxLength=60;event.placeholder='例：1500m、走幅跳';
 const eventChoiceLabel=scheduleElement037('label','種目を選ぶ'),eventChoice=document.createElement('select');
 eventChoice.setAttribute('aria-label','種目を選ぶ');eventChoice.name='event_choice191';eventChoice.style.minHeight='44px';
 eventChoice.add(new Option('一覧から選択（1種目）',''));
 for(const [group,names] of athleteEventGroups157){const optgroup=document.createElement('optgroup');optgroup.label=group;for(const name of names)optgroup.append(new Option(name,name));eventChoice.append(optgroup);}
 eventChoiceLabel.append(eventChoice);event.parentElement.before(eventChoiceLabel);
 const eventHint191=scheduleElement037('small','選ぶと種目名と記録の種類が自動で入ります。');event.parentElement.after(eventHint191);""")
rep("""const value=field('result','記録');value.placeholder='例：4:51.94、2:35:08';unit.onchange=()=>{value.placeholder=unit.value==='seconds'?'例：4:51.94、2:35:08':unit.value==='meters'?'例：5.20':'例：4500';};const wind=""","""const value=field('result','記録');value.placeholder='例：4:51.94、2:35:08';unit.onchange=()=>{value.placeholder=unit.value==='seconds'?'例：4:51.94、2:35:08':unit.value==='meters'?'例：5.20':'例：4500';};
 function syncResultEvent191(apply){
  const name=resultEventName191(event.value),kind=resultEventUnit191(name);
  eventChoice.value=kind?name:'';
  if(kind&&apply){event.value=name;unit.value=kind;unit.onchange();eventHint191.textContent='種目：'+name+' ／ '+({seconds:'タイム',meters:'距離・高さ',points:'得点'}[kind]);}
  else if(!kind)eventHint191.textContent='一覧にない種目は正式名称を入力し、記録の種類を選んでください。';
  return name;
 }
 eventChoice.onchange=()=>{if(eventChoice.value){event.value=eventChoice.value;syncResultEvent191(true);}else{event.value='';eventHint191.textContent='選ぶと種目名と記録の種類が自動で入ります。';}};
 event.oninput=()=>{const c=resultEventName191(event.value);eventChoice.value=resultEventUnit191(c)?c:'';};
 event.onchange=()=>syncResultEvent191(true);
 const wind=""")
rep("form.prepend(title,event.parentElement,value.parentElement,unit.parentElement);","form.prepend(title,eventChoiceLabel,event.parentElement,eventHint191,value.parentElement,unit.parentElement);")
rep("const fields=[date,name,event,unit,value,wind,official,note];","const fields=[date,name,eventChoice,event,unit,value,wind,official,note];")
rep("  unit.value=pending.result_unit;value.value=attempt.displayValue;unit.onchange();","  unit.value=pending.result_unit;value.value=attempt.displayValue;unit.onchange();syncResultEvent191(false);")
rep("  forget();pending=null;phase='edit';form.reset();date.value=trainingToday039();date.max=date.value;unit.onchange();","  forget();pending=null;phase='edit';form.reset();date.value=trainingToday039();date.max=date.value;unit.onchange();eventHint191.textContent='選ぶと種目名と記録の種類が自動で入ります。';")
rep("""   const result=parseCompetition66(value.value,unit.value);
   if(result===null||!name.value.trim()||!event.value.trim()||!date.value||date.value>date.max){status.textContent='大会日・大会名・種目・記録を確認してください。';return;}
   pending={id:crypto.randomUUID(),team_id:team,athlete_id:athlete,competition_date:date.value,competition_name:name.value.trim(),event:event.value.normalize('NFKC').trim(),result_unit:unit.value,""","""   const names191=profileEventNames157(event.value);
   if(names191.length>1&&names191.every(n=>athleteEventKnown157.has(n))){status.textContent='競技記録は1種目ずつ登録してください。';event.focus();return;}
   const eventName191=resultEventName191(event.value),expectedUnit191=resultEventUnit191(eventName191);
   if(expectedUnit191&&expectedUnit191!==unit.value){status.textContent='選択した種目の記録の種類を確認してください。';unit.focus();return;}
   const result=parseCompetition66(value.value,unit.value);
   if(result===null||!name.value.trim()||!eventName191||!date.value||date.value>date.max){status.textContent='大会日・大会名・種目・記録を確認してください。';return;}
   pending={id:crypto.randomUUID(),team_id:team,athlete_id:athlete,competition_date:date.value,competition_name:name.value.trim(),event:eventName191.normalize('NFKC').trim(),result_unit:unit.value,""")
# Only local aggregate displays, preserving each original record and separating units.
rep("const key=JSON.stringify([a.id,r.event,r.result_unit]),old=best.get(key);","const event=resultEventGroup191(r.event,r.result_unit),key=JSON.stringify([a.id,event,r.result_unit]),old=best.get(key);")
rep("category:a.competition_category,event:r.event,unit:r.result_unit,value:v,date:r.competition_date","category:a.competition_category,event,unit:r.result_unit,value:v,date:r.competition_date")
rep("const key=JSON.stringify([row.event,row.result_unit]);if(!groups.has(key))groups.set(key,{event:row.event,unit:row.result_unit,days:new Map()});","const event=resultEventGroup191(row.event,row.result_unit),key=JSON.stringify([event,row.result_unit]);if(!groups.has(key))groups.set(key,{event,unit:row.result_unit,days:new Map()});")
rep("種目・単位の表記が一致する記録のみ比較し、風速・規格など公認条件の完全判定は未対応。","既知の同じ種目名の表記ゆれをまとめ、記録の単位が一致するものを比較します。風速・規格など公認条件の完全判定は未対応。")
rep("new Set(rows.map(r=>r.event||''))","new Set(rows.map(r=>resultEventGroup191(r.event,r.result_unit)))")
rep("r.event===event.select.value","resultEventGroup191(r.event,r.result_unit)===event.select.value")
p.write_text(s)
