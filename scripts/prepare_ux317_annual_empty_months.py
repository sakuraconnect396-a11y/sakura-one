"""Compact consecutive verified-empty annual months; exact UX316 overlay only."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
if hashlib.sha256(p.read_bytes()).hexdigest()!='5f3c8c09d16d2356338c220f1629e0ba33b0aa2599ed9d4092f9dc4fb5019fb2':
 raise ValueError('Unexpected base; review current source before integration')
x=p.read_text()
def replace(a,b):
 global x
 if x.count(a)!=1:raise ValueError(('Unexpected anchor count',x.count(a),a[:80]))
 x=x.replace(a,b)
replace("""   for(let m=3;m<15;m++){
    const start=iso(year,m,1),end=iso(year,m+1,0),box=scheduleElement037('section');
    box.append(scheduleButton037((m%12+1)+'月',()=>{month=new Date(year,m,1);day=start;setMode(false);}));
    const monthRows=annualRows.filter(r=>r.start_date<=end&&r.end_date>=start);""","""   // Group only consecutive, verified empty months. Every month keeps its
   // original one-tap navigation; unverified/loading months are never empty.
   let emptyMonthsUx317=[];
   const monthButtonUx317=(m,start)=>scheduleButton037((m%12+1)+'月',()=>{month=new Date(year,m,1);day=start;setMode(false);});
   function flushEmptyUx317(){
    if(!emptyMonthsUx317.length)return;
    const box=scheduleElement037('section');
    if(emptyMonthsUx317.length===1){
     const {m,start}=emptyMonthsUx317[0];
     box.append(monthButtonUx317(m,start),scheduleElement037('p','予定なし'));
    }else{
     box.dataset.annualEmptyUx317='';
     const label=scheduleElement037('p','予定なし（'+emptyMonthsUx317.length+'か月）');
     const grid=scheduleElement037('div');grid.className='annual-empty-grid-ux317';
     grid.setAttribute('role','group');grid.setAttribute('aria-label',label.textContent);
     for(const {m,start} of emptyMonthsUx317)grid.append(monthButtonUx317(m,start));
     box.append(label,grid);
    }
    display.append(box);emptyMonthsUx317=[];
   }
   for(let m=3;m<15;m++){
    const start=iso(year,m,1),end=iso(year,m+1,0);
    const monthRows=annualRows.filter(r=>r.start_date<=end&&r.end_date>=start);
    if(!monthRows.length&&calendarVerified222()){emptyMonthsUx317.push({m,start});continue;}
    flushEmptyUx317();
    const box=scheduleElement037('section');
    box.append(monthButtonUx317(m,start));""")
replace("""    if(!monthRows.length)box.append(scheduleElement037('p',calendarVerified222()?'予定なし':calendarUnknown222()));
    display.append(box);
   }
   return;""","""    if(!monthRows.length)box.append(scheduleElement037('p',calendarUnknown222()));
    display.append(box);
   }
   flushEmptyUx317();
   return;""")
replace('<style id="parentJointUx315Style">','''<style id="annualEmptyUx317Style">
#seasonSchedule037 [data-annual-empty-ux317]{margin:8px 0;padding:8px 0}
#seasonSchedule037 [data-annual-empty-ux317]>p{margin:0 0 6px;font-size:1em;overflow-wrap:anywhere}
#seasonSchedule037 .annual-empty-grid-ux317{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px}
#seasonSchedule037 .annual-empty-grid-ux317>button{min-width:0;min-height:44px;width:100%;padding:8px 2px;margin:0;white-space:normal;overflow-wrap:anywhere}
</style><style id="parentJointUx315Style">''')
p.write_text(x)
print(hashlib.sha256(p.read_bytes()).hexdigest())
