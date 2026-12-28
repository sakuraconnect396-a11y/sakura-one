"""Exact Beta270: present a custom joint practice caption before its type/site metadata."""
import sys,hashlib
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='d77924422395ceb0c0ccfd63519901b8578a83bc18428588627432aa185f7a72'
x=p.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a[:180],x.count(a));x=x.replace(a,b)
rep('function calendarEventPreview251(button,rows,date,siteNames=null){','''// Only for a typed team joint practice name. Its stored classification and
// complete title are deliberately unchanged; an athlete's free text is not parsed.
function calendarJointCaption271(row){
 if(!row||row.common===false||row.menu||(row.kind||row.event_type)!=='practice'||typeof row.title!=='string')return '';
 if(row.title.trim()==='合同練習')return '合同練習';
 const m=row.title.trim().match(/^合同練習 ／ (.+)$/s);
 return m?m[1].trim().replace(/\\s+/g,' '):'';
}
function calendarEventPreview251(button,rows,date,siteNames=null){''')
rep("items.push({name:Array.from(name).slice(0,120).join(''),time,siteId,site,siteLabel});","items.push({name:Array.from(name).slice(0,120).join(''),time,siteId,site,siteLabel,customJoint:calendarJointCaption271(r)});")
rep("const caption=first.siteLabel?(genericPractice?first.siteLabel:first.name.includes(first.siteLabel)?first.name:first.siteLabel+' '+first.name):first.name;","const caption=first.customJoint||(first.siteLabel?(genericPractice?first.siteLabel:first.name.includes(first.siteLabel)?first.name:first.siteLabel+' '+first.name):first.name);")
rep("title.title=[first.site,first.name].filter(Boolean).join(' ／ ');preview.append(title);","title.title=[first.site,first.name].filter(Boolean).join(' ／ ');preview.append(title);\n if(first.customJoint&&first.siteLabel){const site=scheduleElement037('small',first.siteLabel);site.dataset.previewSite271='';site.title=first.site;preview.append(site);}")
rep("function planned(key,title,kind,body,notes){","function planned(key,title,kind,body,notes,shortTitle=''){")
rep("const menu=typeof body==='string'&&body.trim()?body.trim().split('\\n').filter(Boolean).slice(0,2).join('\\n'):title;","const menu=shortTitle||(typeof body==='string'&&body.trim()?body.trim().split('\\n').filter(Boolean).slice(0,2).join('\\n'):title);")
rep("planned('event:'+r.id+':'+date,title,kindLabel,r.practiceText||parts.menu,r.menu?r.menuNotes:parts.notes);","const jointCaption=calendarJointCaption271(r);\n       const shortTitle=jointCaption?(r.cancelled?'中止 ／ ':'')+jointCaption+(location?' ／ '+location:''):'';\n       planned('event:'+r.id+':'+date,title,kindLabel,r.practiceText||parts.menu,r.menu?r.menuNotes:parts.notes,shortTitle);")
rep("plan.append(scheduleElement037('summary','予定 ／ '+(text.split('\\n')[0]||r.title)),scheduleElement037('p',text));","const jointCaption=calendarJointCaption271(r);\n       const location=r.calendar_location_id?locationNames.get(r.calendar_location_id)||r.location:r.location;\n       plan.append(scheduleElement037('summary',(jointCaption&&r.cancelled?'中止 ／ ':'予定 ／ ')+(jointCaption?jointCaption+(location?' ／ '+location:''):(text.split('\\n')[0]||r.title))),scheduleElement037('p',text));\n       if(jointCaption&&text!==r.title)plan.append(scheduleElement037('p',r.title));")
rep('</style><style id="calendarAttend256Style">','''</style><style id="customJointCaption271">
#cloud20 [data-calendar-preview251] [data-preview-site271]{display:block;min-width:0;max-width:100%;overflow-wrap:anywhere;font-size:.72rem;font-weight:700;line-height:1.25;margin-top:2px;color:inherit}
</style><style id="calendarAttend256Style">''')
rep('更新270','更新271')
p.write_text(x)
