"""Scale itinerary and packing text with user font size; preserve line breaks."""
from pathlib import Path
from hashlib import sha256
import sys

p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if sha256(raw).hexdigest()!='79e0ccb60a835089b5e5590251cbf3ff03fa24424f140b9d90fbb6f35b7e35bc':
 raise ValueError('Unexpected UX352 baseline; review integration first')
x=raw.decode()
def one(a,b):
 global x
 if x.count(a)!=1:raise ValueError('Unexpected anchor '+a[:80])
 x=x.replace(a,b,1)
one('<style id="parentJointUx315Style">','''<style id="tripInstructionsUx353Style">
#cloud20 .trip-card-ux353>summary{font-size:.95rem;line-height:1.4;min-height:44px;box-sizing:border-box;padding-block:.25rem;overflow-wrap:anywhere}
#cloud20 .trip-line-ux353{font-size:.95rem;line-height:1.5;margin:.45rem 0;overflow-wrap:anywhere}
#cloud20 .trip-value-ux353{white-space:pre-wrap;overflow-wrap:anywhere;display:inline-block;max-width:100%;vertical-align:baseline}
#cloud20 .trip-line-ux353[data-multiline] .trip-value-ux353{display:block}
</style>
<style id="parentJointUx315Style">''')
one("function tripCard049(team,event,coach,current){\n const card=document.createElement('details');","function tripCard049(team,event,coach,current){\n const card=document.createElement('details');card.className='trip-card-ux353';")
one(" function renderPlan(plan,active,notice='',restore=null){",""" // Display exactly the existing authorized text, including the author's line breaks.
 function tripLineUx353(label,value){
  const row=scheduleElement037('p');row.className='trip-line-ux353';
  const content=scheduleElement037('span',value);content.className='trip-value-ux353';
  if(/[\\r\\n]/.test(value))row.setAttribute('data-multiline','');
  row.append(scheduleElement037('strong',label+'：'),content);return row;
 }
 function renderPlan(plan,active,notice='',restore=null){""")
one("if(value)body.append(scheduleElement037('p',label+'：'+value));","if(value)body.append(tripLineUx353(label,value));")
one("for(const [name,label] of fields)if(tx.payload[name])preview.append(scheduleElement037('p',label+'：'+tx.payload[name]));","for(const [name,label] of fields)if(tx.payload[name])preview.append(tripLineUx353(label,tx.payload[name]));")
p.write_text(x)
print(sha256(p.read_bytes()).hexdigest())
