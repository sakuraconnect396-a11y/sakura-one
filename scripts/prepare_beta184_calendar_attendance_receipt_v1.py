"""Beta183 -> 184: verify calendar attendance write acknowledgements strictly."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1]);s=p.read_text()
assert hashlib.sha256(p.read_bytes()).hexdigest()=='ab5d4996697990130bd247ca69184e25c581c070ad2a83d1188c8e56eccbcf07'
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
rep('（更新183）','（更新184）')
rep(" let version=0,week=null,answers=[],notices=[],ready=false,profile=null,ageSupported=false;",""" let version=0,week=null,answers=[],notices=[],ready=false,profile=null,ageSupported=false;
 const uncertain184=new Map(),answerKey184=(id,row,date)=>JSON.stringify([id,row?.event_id||null,row?null:date]);
 const uncertainAt184=(row,date,id=person.value)=>uncertain184.get(answerKey184(id,row,date));""")
rep("   ready=true;settings();","   uncertain184.clear();ready=true;settings();")
rep(" const state97=row=>!row||row.status==='attending'?'参加予定':row.status==='absent'?'欠席':row.status==='undecided'?'未定':'確認が必要';"," const state97=row=>row&&uncertainAt184(row,null,row.athlete_id)?'確認が必要':!row||row.status==='attending'?'参加予定':row.status==='absent'?'欠席':row.status==='undecided'?'未定':'確認が必要';")
rep("   const label=absent?'欠席':state97(row);","   const label=uncertainAt184(row,date)?'確認が必要':absent?'欠席':state97(row);")
rep("  if(events.length)return events.some(r=>r.status==='attending');","  if(events.length)return events.some(r=>state97(r)==='参加予定');")
rep("  return !closed(date)&&!notice(date,person.value)&&!!(week?.days&dayBit105(date));","  return !closed(date)&&!uncertainAt184(null,date)&&!notice(date,person.value)&&!!(week?.days&dayBit105(date));")
rep("  if(notice(date,person.value))labels.push('欠席');","  if(uncertainAt184(null,date))labels.push('確認が必要');else if(notice(date,person.value))labels.push('欠席');")
rep("button.dataset.visit=new Set(labels).size>1?'mixed':absent?'absent':labels.length&&labels[0]!=='参加'?'neutral':'planned';","button.dataset.visit=new Set(labels).size>1?'mixed':labels.includes('確認が必要')?'neutral':absent?'absent':labels.length&&labels[0]!=='参加'?'neutral':'planned';")
rep("   const badge=scheduleElement037('strong',familyDateLabelV1(event?.event_date||date)+' ／ '+(absent?'欠席':state97(row)));\n   badge.className='state97';badge.dataset.state=absent?'欠席':state97(row);","""   const pending=uncertainAt184(row,date,id);
   const shown=pending?'確認が必要':absent?'欠席':state97(row);
   const badge=scheduleElement037('strong',familyDateLabelV1(event?.event_date||date)+' ／ '+shown);
   badge.className='state97';badge.dataset.state=shown;""")
rep("   if(absent)box.append(scheduleElement037('p','欠席連絡済み：'+old.reason));\n   if(row&&state97(row)==='確認が必要'){box.append(scheduleElement037('p','出欠の状態を確認できません。最新の回答を読み直してください。'),scheduleButton037('最新の回答を確認',load));root.append(box);return;}","""   if(pending){
    box.append(scheduleElement037('p','変更を確認できません。最新の回答を確認してください。'));
    if(pending.reason)box.append(scheduleElement037('p','送信前の理由：'+pending.reason));
    box.append(scheduleButton037('最新の回答を確認',load));root.append(box);return;
   }
   if(absent)box.append(scheduleElement037('p','欠席連絡済み：'+old.reason));
   if(row&&state97(row)==='確認が必要'){box.append(scheduleElement037('p','出欠の状態を確認できません。最新の回答を読み直してください。'),scheduleButton037('最新の回答を確認',load));root.append(box);return;}""")
rep("    if(!current()||version!==turn||send.disabled)return;","    if(!current()||version!==turn||send.disabled||uncertainAt184(row,date,id))return;")
rep("     let result;\n     if(row){","     let result;const expected={status:absent||joining?'attending':'absent',reason:absent||joining?null:text};\n     if(row){")
rep("       {status:absent||joining?'attending':'absent',reason:absent||joining?null:text},'PATCH');","       expected,'PATCH');")
rep("     if(result?.length!==1||result[0].athlete_id!==id)throw Error();\n     if(row)Object.assign(row,result[0]);else if(absent)notices=notices.filter(n=>n!==old);else notices.push(result[0]);","""     const saved=Array.isArray(result)&&result.length===1?result[0]:null;
     if(!saved||saved.team_id!==team||saved.athlete_id!==id)throw Error();
     if(row){
      if(saved.event_id!==row.event_id||saved.status!==expected.status||saved.reason!==expected.reason||typeof saved.updated_at!=='string'||!Number.isFinite(Date.parse(saved.updated_at)))throw Error();
      Object.assign(row,{status:saved.status,reason:saved.reason,updated_at:saved.updated_at});
     }else{
      if(saved.practice_date!==date||typeof saved.revision!=='string'||!saved.revision||saved.reason!==(absent?old.reason:text)||(absent&&saved.revision!==old.revision))throw Error();
      if(absent)notices=notices.filter(n=>n!==old);else notices.push(saved);
     }""")
rep("    }catch{msg.replaceChildren('変更を確認できません。最新の回答を確認してください。',scheduleButton037('最新の回答を確認',load));reason.disabled=false;}","""    }catch{
     if(!current()||version!==turn)return;
     uncertain184.set(answerKey184(id,row,date),{reason:text});
     status.textContent='変更を確認できません。最新の回答を確認してください。';draw();
    }""")
p.write_text(s)
