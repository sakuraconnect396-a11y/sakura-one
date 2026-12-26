"""β209 -> β210: preserve unsent answers only in the same attendance list."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='963e523ab4cf899eb92bf31b2a5abf7c4aa289783ef50c7fa0ae2cccf99869aa'
page=p.read_text().replace('（更新209）','（更新210）')
start=page.index('function appendAttendance44(');end=page.index('const pendingMakeup50=',start)
s=page[start:end]
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
rep(" const saving=new Set();",""" const saving=new Set(),attendanceDraft210=new Map();
 const eventStamp210=(row,names)=>{const e=row.team_events;return JSON.stringify([row.event_id,e.event_date,e.end_date,
  e.start_time,e.end_time,e.event_type,e.title,e.calendar_location_id,e.location,e.notes,names.get(e.calendar_location_id)]);};
 const savedStamp210=(row,names)=>JSON.stringify([eventStamp210(row,names),row.status,row.reason,row.updated_at]);
""")
rep("inner(title,event_date,end_date,event_type,location,notes,cancelled,attendance_required,calendar_location_id)","inner(title,event_date,end_date,start_time,end_time,event_type,location,notes,cancelled,attendance_required,calendar_location_id)")
rep("   const locations=await scheduleRows037('team_locations',{team_id:'eq.'+team,select:'id,name',order:'name,id'}).catch(()=>[]);",
"""   const locations=await scheduleRows037('team_locations',{team_id:'eq.'+team,select:'id,name',order:'name,id'}).catch(error=>{
    if(current()&&(error?.isAccessError||error?.isKnownAuthError)){attendanceDraft210.clear();previousDraft=null;}
    return [];
   });""")
rep("   const names=new Map(locations.map(l=>[l.id,l.name]));","""   const names=new Map(locations.map(l=>[l.id,l.name]));
   // Only freshly authorized, unambiguous, unchanged rows may recover input.
   const eligible210=new Map(),invalidated210=new Set();
   for(const r of rows)eligible210.set(r.event_id,eligible210.has(r.event_id)?null:r);
   for(const [eventId,draft] of attendanceDraft210){
    const r=eligible210.get(eventId);
    if(!r||athlete.status!=='active'||attendanceInFlight199(team,athlete.id,eventId)||
       !['attending','absent','undecided'].includes(r.status)||!Number.isFinite(Date.parse(r.updated_at))||
       draft.stamp!==savedStamp210(r,names)){attendanceDraft210.delete(eventId);if(r)invalidated210.add(eventId);}
   }""")
rep("    const draft199=()=>JSON.stringify([status.value,category.value,reason.value]);","""    const draft199=()=>JSON.stringify([status.value,category.value,reason.value]);
    const effective210=()=>JSON.stringify([status.value,status.value==='absent'?category.value:'',status.value==='absent'?reason.value:'']);
    let initial210=effective210();
    const remember210=()=>{
     if(!current()||!form.isConnected||stale||savingRow||athlete.status!=='active'||
        eligible210.get(row.event_id)!==row||attendanceInFlight199(team,athlete.id,row.event_id))return;
     if(effective210()===initial210)attendanceDraft210.delete(row.event_id);
     else attendanceDraft210.set(row.event_id,{stamp:savedStamp210(row,names),status:status.value,
      category:status.value==='absent'?category.value:'',reason:status.value==='absent'?reason.value:''});
    };
    const recovered210=attendanceDraft210.get(row.event_id);
    if(recovered210&&eligible210.get(row.event_id)===row){
     status.value=recovered210.status;category.value=recovered210.category;reason.value=recovered210.reason;
     msg.textContent='未送信の入力を保持しています。内容を確認して保存してください。';
    }else if(invalidated210.has(row.event_id))msg.textContent='予定や回答が変更されたため、最新の内容を確認して入力し直してください。';""")
rep("status.onchange=()=>{if(!stale)msg.textContent='';sync();};category.onchange=reason.oninput=()=>{if(!stale)msg.textContent='';};sync();","status.onchange=()=>{if(!stale)msg.textContent='';sync();remember210();};category.onchange=reason.oninput=()=>{if(!stale)msg.textContent='';remember210();};sync();")
rep("    reload.onclick=()=>load({eventId:row.event_id,status:status.value,category:category.value,reason:reason.value});","""    reload.onclick=()=>{
     attendanceDraft210.delete(row.event_id);
     load({eventId:row.event_id,eventStamp:eventStamp210(row,names),status:status.value,category:category.value,reason:reason.value});
    };""")
rep("if(previousDraft?.eventId===row.event_id&&athlete.status==='active'){","if(previousDraft?.eventId===row.event_id&&previousDraft.eventStamp===eventStamp210(row,names)&&eligible210.get(row.event_id)===row&&athlete.status==='active'){")
rep("    if(athlete.status!=='active'){status.disabled=true;category.disabled=true;reason.disabled=true;save.disabled=true;}",
"""    if(previousDraft?.eventId===row.event_id&&!restore&&athlete.status==='active')
     msg.textContent='予定の内容が変わったため、送信前の入力には戻せません。最新の予定をご確認ください。';
    if(athlete.status!=='active'){status.disabled=true;category.disabled=true;reason.disabled=true;save.disabled=true;}""")
rep("      sync();restore.remove();msg.textContent='送信前の入力に戻しました。まだ保存されていません。';status.focus();","      sync();remember210();restore.remove();msg.textContent='送信前の入力に戻しました。まだ保存されていません。';status.focus();")
rep("     if(phase==='pending'){","     attendanceDraft210.delete(row.event_id);\n     if(phase==='pending'){")
rep("initial199=draft199();sync();restore?.remove();","initial199=draft199();initial210=effective210();sync();restore?.remove();")
rep("     const attempt=startAttendance199(team,athlete.id,row.event_id,'list',payload.reason);if(!attempt)return;","     const attempt=startAttendance199(team,athlete.id,row.event_id,'list',payload.reason);if(!attempt)return;\n     attendanceDraft210.delete(row.event_id);")
rep("initial199=draft199();showBadge199(savedStatus);","initial199=draft199();initial210=effective210();showBadge199(savedStatus);")
rep("  }catch{if(current()){","  }catch(error){if(current()){\n   if(error?.isAccessError||error?.isKnownAuthError){attendanceDraft210.clear();previousDraft=null;}")
p.write_text(page[:start]+s+page[end:])
