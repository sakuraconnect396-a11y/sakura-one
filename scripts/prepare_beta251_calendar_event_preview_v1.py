"""Exact beta249 index -> beta251: show already-authorized event names/start times."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='33fcd6200b65547a26594f69f823c73a0de677f4d27201779d7d05b9816bdf4f'
h=p.read_text()
def rep(a,b):
 global h
 assert h.count(a)==1,(a[:100],h.count(a))
 h=h.replace(a,b)
rep('（更新249）','（更新251）')
rep('function calendarLegend99(){',"""// Preview only rows already filtered for this viewer; no additional lookups.
function calendarEventPreview251(button,rows,date){
 const seen=new Set(),items=[];
 for(const r of rows){
  if(!r||r.cancelled||r.calendar_closure||r.menu||r.readOnly||['closure','goal'].includes(r.kind))continue;
  const name=typeof r.title==='string'?r.title.trim().replace(/\\s+/g,' '):'';
  if(!name||(r.id&&seen.has(r.id)))continue;
  if(r.id)seen.add(r.id);
  // A multi-day event's original start time must not be displayed on later dates.
  const start=r.start_date||r.event_date;
  const time=start===date&&typeof r.start_time==='string'&&/^([01]\\d|2[0-3]):[0-5]\\d(?::[0-5]\\d(?:\\.\\d+)?)?$/.test(r.start_time)?r.start_time.slice(0,5):'';
  items.push({name:Array.from(name).slice(0,120).join(''),time});
 }
 if(!items.length)return;
 items.sort((a,b)=>(a.time||'99:99').localeCompare(b.time||'99:99')||a.name.localeCompare(b.name,'ja'));
 const first=items[0],preview=scheduleElement037('span');preview.className='calendar-event-preview251';preview.dataset.calendarPreview251='';preview.setAttribute('aria-hidden','true');
 if(first.time){const time=scheduleElement037('small',first.time);time.dataset.previewTime251='';preview.append(time);}
 const title=scheduleElement037('span',first.name);title.dataset.previewTitle251='';title.title=first.name;preview.append(title);
 if(items.length>1){const count=scheduleElement037('small','+'+(items.length-1)+'件');count.dataset.previewMore251='';preview.append(count);}
 button.append(preview);
 button.setAttribute('aria-label',(button.getAttribute('aria-label')||date)+' ／ 予定：'+items.slice(0,3).map(x=>[x.time,x.name].filter(Boolean).join(' ')).join('、')+(items.length>3?'、ほか'+(items.length-3)+'件':'')+'。日付を押して詳細を確認');
}
function calendarLegend99(){""")
rep("  calendarAnnotate245(dayButton,day);\n  const value=day;","  calendarAnnotate245(dayButton,day);\n  calendarEventPreview251(dayButton,visibleEvents.filter(r=>familyEventOverlapsV1(r,day,end)),day);\n  const value=day;")
rep("   button.append(marks);grid.append(button);","""   if(calendarVerified222())calendarEventPreview251(button,events,date);
   button.dataset.baseLabel=button.getAttribute('aria-label');
   button.append(marks);grid.append(button);""")
rep("  const publicGuide245=scheduleElement037('p',calendarLegendText245(y));publicGuide245.className='calendar-public-guide245';grid.before(publicGuide245);",
"""  const publicGuide245=scheduleElement037('p',calendarLegendText245(y));publicGuide245.className='calendar-public-guide245';grid.before(publicGuide245);
  if(grid.querySelector('[data-calendar-preview251]')){const previewGuide=scheduleElement037('small','予定名・開始時刻を表示。日付を押すと詳しい予定を確認できます。');previewGuide.className='calendar-preview-guide251';grid.before(previewGuide);}""")
rep('</style></head>','''</style><style id="schedulePreview251Style">
#cloud20 :is(.schedule-grid037,.family-calendar-grid-v1) button .calendar-event-preview251{display:block;box-sizing:border-box;width:100%;max-width:100%;min-width:0;margin:3px auto 2px;padding:2px 1px;border-radius:5px;background:#f8dce9;color:#762349;line-height:1.2;overflow:hidden}
#cloud20 :is(.schedule-grid037,.family-calendar-grid-v1) button .calendar-event-preview251 [data-preview-time251],#cloud20 :is(.schedule-grid037,.family-calendar-grid-v1) button .calendar-event-preview251 [data-preview-more251]{display:block;font-size:clamp(10px,.65rem,13px);font-weight:750;line-height:1.2;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#cloud20 :is(.schedule-grid037,.family-calendar-grid-v1) button .calendar-event-preview251 [data-preview-title251]{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden;overflow-wrap:anywhere;white-space:normal;word-break:break-word;font-size:clamp(11px,.7rem,14px);font-weight:750;line-height:1.25}
#cloud20 :is(.schedule-grid037,.family-calendar-grid-v1) button:is([aria-pressed=true],[aria-current=date]) .calendar-event-preview251{background:#fff1f6;color:#762349}
#cloud20 .calendar-preview-guide251{display:block;color:#664252;font-size:.82rem;line-height:1.4;margin:4px 0;overflow-wrap:anywhere}
</style></head>''')
p.write_text(h)
