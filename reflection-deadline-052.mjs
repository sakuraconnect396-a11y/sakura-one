// Pure logic; callers must supply authorized, eligible athletes and delivery history.
export function reminderCandidates({enabled=false,deadline=null,reminders=false,now,rows=[],deliveredIds=[]}){
 if(typeof enabled!=='boolean'||typeof reminders!=='boolean')throw new Error('Invalid settings');
 if(!enabled||deadline===null)return {overdue:false,candidates:[]};
 const due=Date.parse(deadline),current=Date.parse(now);
 if(!Number.isFinite(due)||!Number.isFinite(current)||!/(Z|[+-]\d{2}:\d{2})$/.test(deadline)||!/(Z|[+-]\d{2}:\d{2})$/.test(now))throw new Error('Invalid timestamp');
 const overdue=current>due;
 const sent=new Set(deliveredIds);
 return {overdue,candidates:overdue&&reminders?[...new Set(rows.filter(r=>r.status==='pending'&&r.eligible===true&&typeof r.athleteId==='string'&&r.athleteId&&!sent.has(r.athleteId)).map(r=>r.athleteId))]:[]};
}
