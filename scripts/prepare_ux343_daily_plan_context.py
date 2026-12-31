"""Review-only: visible time and location on the coach's lower calendar."""
from pathlib import Path
from hashlib import sha256
import sys

p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if sha256(raw).hexdigest()!='ccf2d8db7f02800c219fe0b3f0af5983a81bbac1d74152a1c4885714b35f608a':
 raise ValueError('Unexpected UX342 baseline; review the integration first')
x=raw.decode()
def replace(a,b):
 global x
 if x.count(a)!=1:raise ValueError(('Unexpected anchor',a[:100],x.count(a)))
 x=x.replace(a,b,1)

replace(' function paintMonthlyDiaryV1(){',''' // Only describe already visible, authorized plan rows. The first day's
 // clock time is not repeated on subsequent days of a multi-day event.
 function dailyPlanContextUx343(r,date,location){
  const start=r.start_date||r.event_date;
  const time=start===date&&typeof r.start_time==='string'&&/^([01]\\d|2[0-3]):[0-5]\\d(?::[0-5]\\d(?:\\.\\d+)?)?$/.test(r.start_time)?r.start_time.slice(0,5):'';
  return [time,typeof location==='string'?location.trim():''].filter(Boolean).join(' ／ ');
 }
 function dailyPlanLabelUx343(host,context){
  if(!context)return;
  const label=scheduleElement037('span');label.dataset.dailyPlanContextUx343='';
  const time=context.match(/^([01]\\d|2[0-3]):[0-5]\\d(?= ／ |$)/);
  if(time){const clock=scheduleElement037('span',time[0]);clock.dataset.dailyPlanClockUx343='';label.append(clock,document.createTextNode(context.slice(time[0].length)));}
  else label.textContent=context;
  host.prepend(label);
 }
 function paintMonthlyDiaryV1(){''')
replace("  const id=person.select.value,teamWide=coach&&!id;","  const id=person.select.value,teamWide=coach&&!id;\n  logMonthPanel.toggleAttribute('data-daily-plan-team-ux343',teamWide);")
replace("function planned(key,title,kind,body,notes,shortTitle=''){","function planned(key,title,kind,body,notes,shortTitle='',context='',fallback=title){")
replace("const menu=shortTitle||(typeof body==='string'&&body.trim()?body.trim().split('\\n').filter(Boolean).slice(0,2).join('\\n'):title);","const menu=shortTitle||(typeof body==='string'&&body.trim()?body.trim().split('\\n').filter(Boolean).slice(0,2).join('\\n'):fallback);")
replace("""      summary.setAttribute('aria-label',title+' ／ '+menu+' 詳細を開く');
      summary.append(diarySheetColumns134({row:{},menu,kind,planned:true}));entry.append(summary,scheduleElement037('p',title));""","""      summary.setAttribute('aria-label',[title,context,menu].filter(Boolean).join(' ／ ')+' 詳細を開く');
      const columns=diarySheetColumns134({row:{},menu,kind,planned:true});
      dailyPlanLabelUx343(columns.querySelector('.diary-sheet-menu134'),context);
      summary.append(columns);entry.append(summary,scheduleElement037('p',title));""")
replace("""       const shortTitle=jointCaption?(r.cancelled?'中止 ／ ':'')+jointCaption+(location?' ／ '+location:''):'';
       planned('event:'+r.id+':'+date,title,kindLabel,r.practiceText||parts.menu,r.menu?r.menuNotes:parts.notes,shortTitle);""","""       const shortTitle=jointCaption?(r.cancelled?'中止 ／ ':'')+jointCaption:'';
       const fallback=(r.cancelled?'中止 ／ ':r.kind==='closure'?'休み ／ ':'')+(r.menu?(r.practiceText||r.title).split('\\n')[0]:r.title);
       planned('event:'+r.id+':'+date,title,kindLabel,r.practiceText||parts.menu,r.menu?r.menuNotes:parts.notes,shortTitle,dailyPlanContextUx343(r,date,location),fallback);""")
replace("""       plan.append(scheduleElement037('summary',(jointCaption&&r.cancelled?'中止 ／ ':'予定 ／ ')+(jointCaption?jointCaption+(location?' ／ '+location:''):(text.split('\\n')[0]||r.title))),scheduleElement037('p',text));""","""       const summary=scheduleElement037('summary',(r.cancelled?'中止 ／ ':'予定 ／ ')+(jointCaption||text.split('\\n')[0]||r.title));
       dailyPlanLabelUx343(summary,dailyPlanContextUx343(r,date,location));
       plan.dataset.teamMenuEntry='event:'+r.id+':'+date;
       if(oldScope===scope&&openPlans.has(plan.dataset.teamMenuEntry))plan.open=true;
       plan.append(summary,scheduleElement037('p',text));""")
replace('<style id="parentJointUx315Style">','''<style id="dailyPlanContextUx343Style">
#cloud20 .athlete-daily-list-v1 [data-daily-plan-context-ux343]{display:block;font-size:.8rem;font-weight:700;color:#784061;line-height:1.35;overflow-wrap:anywhere;white-space:normal;min-width:0;margin-bottom:2px}
#cloud20 .athlete-daily-list-v1 [data-daily-plan-clock-ux343]{white-space:nowrap;font-variant-numeric:tabular-nums}
#cloud20 [data-daily-plan-team-ux343]{container-type:inline-size;container-name:daily-plan-ux343}
@container daily-plan-ux343 (max-width:13.5rem){
 #cloud20 [data-daily-plan-team-ux343] .diary-sheet-head134{grid-template-columns:2.3rem minmax(0,1fr) 2.3rem}
 #cloud20 [data-daily-plan-team-ux343] .athlete-daily-row-v1{grid-template-columns:2.3rem minmax(0,1fr)}
 #cloud20 [data-daily-plan-team-ux343] .diary-sheet-columns134{grid-template-columns:minmax(0,1fr) 2.3rem}
}
</style>
<style id="parentJointUx315Style">''')
p.write_text(x)
print(sha256(p.read_bytes()).hexdigest())
