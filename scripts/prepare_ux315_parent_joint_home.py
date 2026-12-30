"""Review-only overlay for exact formal #120, without changing the live build."""
import hashlib,sys
from pathlib import Path

ALLOWED={
 '9384d904afd42ffa4e414bea8985ae7797e7e10f1f48df1d8082e90a60883b1d',
}
p=Path(sys.argv[1])/'index.html'
if hashlib.sha256(p.read_bytes()).hexdigest() not in ALLOWED:
 raise ValueError('Unexpected base; review current source before integration')
x=p.read_text()
def replace(a,b):
 global x
 if x.count(a)!=1:raise ValueError(('Unexpected anchor count',a[:120],x.count(a)))
 x=x.replace(a,b)
replace("""  // Keep access to team holidays independent of the joint roster service.
  for(const t of teams){""","""  // Keep access to team holidays independent of the joint roster service.
  const jointRowsUx315=[],jointFailuresUx315=[];
  for(const t of teams){""")
replace("""    for(const e of rows){
     if(!children.some(c=>c.team===t&&e.joint_ids_v1?.includes(c.id)))continue;
     const item=scheduleElement037('section');item.className='homeCard52';
     item.append(scheduleElement037('strong',e.title),scheduleElement037('p',[teamLabel(t),e.event_date,e.start_time?.slice(0,5),e.location].filter(Boolean).join(' ／ ')));
     root.append(item);
    }
   }catch{
    if(current())root.append(scheduleElement037('p','合同練習を確認できません。予定画面で再取得してください。'));
   }
  }

  return;""","""    for(const e of rows){
     const affected=children.filter(c=>c.team===t&&e.joint_ids_v1?.includes(c.id));
     if(!affected.length)continue;
     jointRowsUx315.push({event:e,team:t,affected});
    }
   }catch{
    if(!current())return;
    jointFailuresUx315.push(t);
   }
  }
  if(!current())return;
  // One card, chronological across linked teams. The same verified rows and
  // existing schedules remain available; expanding does not read or write.
  if(jointRowsUx315.length){
   jointRowsUx315.sort((a,b)=>a.event.event_date.localeCompare(b.event.event_date)||
    (a.event.start_time||'99:99').localeCompare(b.event.start_time||'99:99')||
    a.team.localeCompare(b.team)||a.event.id.localeCompare(b.event.id));
   const joint=scheduleElement037('section');joint.className='homeCard52';joint.dataset.parentJointUx315='';
   joint.append(scheduleElement037('h3','合同練習の予定'));
   const more=document.createElement('details');
   function appendJointUx315({event:e,team:t,affected},target){
    const item=scheduleElement037('div');item.dataset.parentJointRowUx315='';item.dataset.date=e.event_date;
    const context=scheduleElement037('p',[teamLabel(t),e.event_date,e.start_time?.slice(0,5),e.location].filter(Boolean).join(' ／ '));
    const subject=scheduleElement037('p','対象のお子さん：'+affected.map(c=>typeof c.name==='string'&&c.name.trim()?c.name:'名前を確認できません').join(' ／ '));
    item.append(scheduleElement037('strong',e.title),context,subject);
    target.append(item);
   }
   jointRowsUx315.slice(0,3).forEach(r=>appendJointUx315(r,joint));
   if(jointRowsUx315.length>3){
    more.append(scheduleElement037('summary','ほかの合同練習（あと'+(jointRowsUx315.length-3)+'件）'));
    jointRowsUx315.slice(3).forEach(r=>appendJointUx315(r,more));
    joint.append(more);
   }
   root.append(joint);
  }
  if(jointFailuresUx315.length){
   const warning=scheduleElement037('p','合同練習を確認できません。予定画面で再取得してください。'+(teams.length>1?' 未取得：'+jointFailuresUx315.map(teamLabel).join(' ／ '):''));
   warning.setAttribute('role','status');warning.style.overflowWrap='anywhere';root.append(warning);
  }

  return;""")
replace('<style id="homePriority266Style">','''<style id="parentJointUx315Style">
[data-parent-joint-row-ux315]{border-top:1px solid #e2cbd6;padding:10px 0;overflow-wrap:anywhere;min-width:0}
[data-parent-joint-row-ux315] p{margin:4px 0;line-height:1.5}
[data-parent-joint-ux315]>details>summary{padding:10px 0;min-height:44px;box-sizing:border-box;overflow-wrap:anywhere;cursor:pointer}
</style><style id="homePriority266Style">''')
p.write_text(x)
print(hashlib.sha256(p.read_bytes()).hexdigest())
