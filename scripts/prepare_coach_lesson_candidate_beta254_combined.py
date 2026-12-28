"""Isolated beta254 combined candidate only. Never deploy before server contract/backup approval."""
import hashlib,sys,shutil
from pathlib import Path
root=Path(__file__).resolve().parents[1]
dist=Path(sys.argv[1])
p=dist/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='e453b696f01e3c75bdedc240cbcb594db96809572b962f372f83c2dc05c3591b'
# Preserve exact current fixture-only files; reject any newer demo before changing anything.
old_demo={
 'demo-private-lesson-v1.html':'70fe2f605ca1dd2e96bcbc532fa369dbe79c17c9e9a0e6790add689e61ff9120',
 'demo-private-lesson-v1.mjs':'177e00e26c223b303074316f4ebab2902dc6b198567158dd030a1bd87f55da34',
 'demo-private-lesson-v1.css':'3126ad036efcd5e74d9fec9e7ff94013e847fa9f5d201008a62cea7eb1ad998e',
 'private-lesson-booking-v1.mjs':'080d0ed770f129b5dcc317324e5c8224c0d552058a670816687ec013114ca487',
}
for name,sha in old_demo.items():
 assert hashlib.sha256((dist/name).read_bytes()).hexdigest()==sha,(name,'unexpected existing asset')
assert hashlib.sha256((dist/'demo-lesson-holidays-v1.mjs').read_bytes()).hexdigest()=='f231d9cc5503a503520215374ba41672f2861f4198c93747149ab1e803a39447'
h=p.read_text()
def rep(a,b):
 global h
 assert h.count(a)==1,(a[:100],h.count(a))
 h=h.replace(a,b)
rep(" view.replaceChildren(controls,person.wrap,filter.wrap,nav,create,message,rosterRecover186,editor,display,details,meetOverview243);",""" view.replaceChildren(controls,person.wrap,filter.wrap,nav,create,message,rosterRecover186,editor,display,details,meetOverview243);
 // Separate feature: only mounts after its own authenticated read succeeds.
 const lessonRoot=document.createElement('section');lessonRoot.hidden=true;
 let lessonController=null;
 const updateLesson=()=>lessonController?.update({month:plannerIso26(month).slice(0,7),day,athlete:person.select.value,annual,
  visible:!annual&&(coach||people.has(person.select.value))});
 if(coach&&base==='https://ueyiqauadzsghsvwchhj.supabase.co'){
  import('./private-lesson-booking-v1.mjs').then(({mountPrivateLessonV1})=>{
   if(!current())return;
   lessonController=mountPrivateLessonV1(lessonRoot,{team,coach,athletes,call:(rpc,payload)=>request('/rest/v1/rpc/'+rpc,{method:'POST',body:JSON.stringify(payload)}),current,calendar:()=>display,daily:()=>logMonthPanel});
   if(!annual&&details.isConnected&&!lessonRoot.isConnected)details.append(lessonRoot);
   updateLesson();
  }).catch(()=>{lessonRoot.hidden=true;});
 }""")
rep("  restoreDiary89();display.replaceChildren();details.replaceChildren();meetOverview243.replaceChildren();","  restoreDiary89();display.replaceChildren();details.replaceChildren();meetOverview243.replaceChildren();\n  if(annual)updateLesson();")
rep("  if(dayInfo245){const note=scheduleElement037('p',dayInfo245);note.className='calendar-public-detail245';details.append(note);}","""  if(dayInfo245){const note=scheduleElement037('p',dayInfo245);note.className='calendar-public-detail245';details.append(note);}
  if(coach){details.append(lessonRoot);updateLesson();}""")
rep("  paintMonthlyDiaryV1();jumpToDailyTodayV2();","  paintMonthlyDiaryV1();jumpToDailyTodayV2();lessonController?.mark();")
rep('</style></head>','''</style><style id="privateLessonCandidateStyle">
#cloud20 .private-lesson-panel-v1{border:1px solid #dbb4c5;background:#fff0f6;border-radius:12px;margin:8px 0;padding:10px;min-width:0;overflow-wrap:anywhere}
#cloud20 .private-lesson-panel-v1[hidden]{display:none!important}
#cloud20 .private-lesson-panel-v1 h4{font-size:1.1rem;color:#82224b;margin:2px 0 8px}
#cloud20 .private-lesson-panel-v1 h5{font-size:.95rem;margin:12px 0 4px}
#cloud20 .private-lesson-panel-v1 button{min-height:44px;margin:3px 0;width:100%;font-size:.875rem;white-space:normal;overflow-wrap:anywhere}
#cloud20 .private-lesson-panel-v1 label{display:grid;gap:4px;min-width:0;margin:6px 0}
#cloud20 .private-lesson-panel-v1 :is(input,select,textarea){width:100%;min-width:0;box-sizing:border-box;font-size:16px}
#cloud20 .private-lesson-panel-v1 fieldset{min-width:0;border:1px solid #ddbacb;border-radius:8px;padding:8px}
#cloud20 .lesson-time-v1{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px}
#cloud20 .lesson-slot-v1,#cloud20 .lesson-card-v1{border:1px solid #e6c9d7;border-radius:8px;margin:6px 0;padding:8px;background:#fff8fb}
#cloud20 .lesson-card-v1 strong,#cloud20 .lesson-card-v1 b{display:block;overflow-wrap:anywhere}
#cloud20 .lesson-option-v1{border-top:1px solid #e6c9d7;padding:6px 0;font-size:.9rem}
#cloud20 [data-lesson-state-v1]{color:#814000}
#cloud20 [data-lesson-state-v1=confirmed]{color:#176547}
#cloud20 [data-lesson-state-v1=cancelled]{color:#66505b}
#cloud20 .schedule-grid037 [data-lesson-marker-v1]{display:block;background:#e0f0e8;color:#176547;border-radius:4px;font-size:.72rem;font-weight:800;overflow-wrap:anywhere}
#cloud20 .lesson-start-v1{display:block;letter-spacing:-.04em;overflow-wrap:anywhere}
.lesson-detail-v1{box-sizing:border-box;width:min(90vw,26rem);max-height:85vh;overflow:auto;overflow-wrap:anywhere;border:1px solid #dbb4c5;border-radius:14px;padding:16px;color:#271620;background:#fff}
.lesson-detail-v1::backdrop{background:#25152566}
.lesson-detail-v1 p{white-space:pre-wrap}
.lesson-days-v1 strong{display:block;margin-top:8px}
.lesson-memo-v1{display:block;max-width:100%;min-height:44px;background:#e0f0e8;color:#17543a;font-weight:700;border:0;border-radius:7px;padding:6px 8px;margin:3px 0;white-space:normal;overflow-wrap:anywhere}
</style></head>''')
p.write_text(h)
for name in old_demo:shutil.copyfile(root/name,dist/name)
