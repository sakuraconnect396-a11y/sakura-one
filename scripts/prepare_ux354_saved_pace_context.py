"""Expose the distance, target time and interval of saved pace settings before opening."""
from pathlib import Path
from hashlib import sha256
import sys

p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if sha256(raw).hexdigest()!='d9a55c23c1f248cf1d2308030a4415475ac74e629defa328e0df98a374bbe27c':
 raise ValueError('Unexpected UX353 baseline; review integration first')
x=raw.decode()
def one(a,b):
 global x
 if x.count(a)!=1:raise ValueError('Unexpected anchor '+a[:80])
 x=x.replace(a,b,1)
one('<style id="parentJointUx315Style">','''<style id="savedPaceUx354Style">
#development038 .saved-pace-ux354{display:block;min-height:44px;box-sizing:border-box;width:100%;text-align:left;white-space:normal;overflow-wrap:anywhere;margin-block:.4rem;padding:.5rem .65rem}
#development038 .saved-pace-ux354-title{display:block;font-weight:700;font-size:1rem;line-height:1.35}
#development038 .saved-pace-ux354-context{display:flex;flex-wrap:wrap;gap:.12rem .7rem;font-size:.85rem;line-height:1.4;margin-top:.2rem}
#development038 .saved-pace-ux354-context>span{max-width:100%;overflow-wrap:anywhere}
</style>
<style id="parentJointUx315Style">''')
one('function appendPace038(root,current){','let savedPaceDescriptionUx354=0;\nfunction appendPace038(root,current){')
one("""   for(const row of rows)saved.append(scheduleButton037(row.name,()=>{
    if(!current())return;
    const raw={...row,seconds:Number(row.seconds).toFixed(3)};
    examples.select.value='';
    for(const key of ['name','distance','seconds','segment'])form.elements[key].value=String(raw[key]??'');
    show(raw,resultStatus295,true);
   }));""","""   for(const row of rows){
    const button=scheduleButton037('',()=>{
     if(!current()||!saved.contains(button))return;
     const raw={...row,seconds:Number(row.seconds).toFixed(3)};
     examples.select.value='';
     for(const key of ['name','distance','seconds','segment'])form.elements[key].value=String(raw[key]??'');
     show(raw,resultStatus295,true);
    });
    button.classList.add('saved-pace-ux354');
    const title=scheduleElement037('span',row.name);title.className='saved-pace-ux354-title';
    const context=scheduleElement037('span');context.className='saved-pace-ux354-context';
    context.id='saved-pace-ux354-'+(++savedPaceDescriptionUx354);
    const metric=value=>value!=null&&value!==''&&Number.isFinite(Number(value))&&Number(value)>0?Number(value).toLocaleString('ja-JP',{maximumFractionDigits:3})+'m':'未確認';
    context.append(scheduleElement037('span','距離 '+metric(row.distance)),
     scheduleElement037('span','目標 '+(Number(row.seconds)>0?paceTime038(row.seconds):'未確認')),
     scheduleElement037('span','区間 '+metric(row.segment)));
    // Keep the existing name for the control, expose distinguishing values
    // as visible text and the accessible description, without a second tap.
    button.setAttribute('aria-label',String(row.name??''));
    button.setAttribute('aria-describedby',context.id);
    button.append(title,context);saved.append(button);
   }""")
p.write_text(x)
print(sha256(p.read_bytes()).hexdigest())
