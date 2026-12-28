"""β208 -> β209: preserve only unsent reasons in the same calendar view."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='b68bc40aebbca0b442c4cbeaae329beb6923b01a48333b9cb07714d2fcd64d49'
page=p.read_text().replace('（更新208）','（更新209）')
start=page.index('function familyWeek90(');end=page.index('const diaryColors98=',start)
s=page[start:end]
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
rep(' const weekPending185=new Map();',''' const weekPending185=new Map();
 // This memory belongs only to this mounted team / actual role / member view.
 // A read refresh deliberately discards drafts instead of trusting stale scope.
 const absenceDraft209=new Map();
 function forgetReason209(id,row,date){
  for(const [key,draft] of absenceDraft209)
   if(draft.id===id&&(row?draft.event===row.event_id:draft.event===null&&draft.date===date))absenceDraft209.delete(key);
 }
 function reasonStamp209(row,date,locations){
  const e=row?.team_events;
  return JSON.stringify(row?[row.event_id,row.status,row.reason,row.updated_at,
   e.event_date,e.end_date,e.start_time,e.event_type,e.title,e.calendar_location_id,e.location,locations.get(e.calendar_location_id)]:
   [date,week?.revision,week?.days,week?.course,week?.age_band]);
 }''')
rep('  const turn=++version,id=person.value;','  absenceDraft209.clear();\n  const turn=++version,id=person.value;')
rep('''   if(pending){
    box.append''','''   if(pending){
    forgetReason209(id,row,date);
    box.append''')
rep('''   const reason=document.createElement('textarea');reason.placeholder='欠席理由（必須）';reason.setAttribute('aria-label','欠席理由（必須）');reason.maxLength=200;
   if(!absent)box.append(reason);''','''   const reason=document.createElement('textarea');reason.placeholder='欠席理由（必須）';reason.setAttribute('aria-label','欠席理由（必須）');reason.maxLength=200;
   const draftKey209=JSON.stringify([id,row?.event_id||null,date]),stamp209=reasonStamp209(row,date,locations);
   if(absent)forgetReason209(id,row,date);
   else{
    const prior=absenceDraft209.get(draftKey209);
    if(prior&&prior.stamp===stamp209)reason.value=prior.text;
    else absenceDraft209.delete(draftKey209);
    reason.oninput=()=>{
     if(!current()||version!==turn||!reason.isConnected||uncertainAt184(row,date,id))return;
     if(reason.value)absenceDraft209.set(draftKey209,{id,event:row?.event_id||null,date,stamp:stamp209,text:reason.value});
     else absenceDraft209.delete(draftKey209);
    };
    box.append(reason);
   }''')
rep("    const attempt=row?startAttendance199(team,id,row.event_id,'calendar',text):null;if(row&&!attempt)return;",
"""    const attempt=row?startAttendance199(team,id,row.event_id,'calendar',text):null;if(row&&!attempt)return;
    forgetReason209(id,row,date);""")
rep('  const key=answerKey184(detail.id,row,null);','  const key=answerKey184(detail.id,row,null);\n  forgetReason209(detail.id,row,null);')
p.write_text(page[:start]+s+page[end:])
