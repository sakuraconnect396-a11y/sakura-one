"""Review-only: reveal the existing plotted record values on touch and select."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if hashlib.sha256(raw).hexdigest()!='536adef63fd7a87d9b484a9a9b3caed9219a956788c90074deed9deaa77d0342':
 raise ValueError('Unexpected UX359 baseline')
s=raw.decode()
def one(a,b):
 global s
 if s.count(a)!=1:raise ValueError('Ambiguous growth readout anchor')
 s=s.replace(a,b,1)
one("plot244.append(dates244);\nconst legend244=", """plot244.append(dates244);
// Existing graph points carry only an SVG title, which is not a reliable
// touch readout. Use the same filtered daily-best points and no new request.
const pointLabelUx360=scheduleElement037('label','大会日の記録');
const pointSelectUx360=document.createElement('select');pointSelectUx360.setAttribute('aria-label','大会日の記録');
pointSelectUx360.style.cssText='width:100%;max-width:100%;min-width:0;min-height:44px;font-size:.95rem;';
pointLabelUx360.style.cssText='display:block;min-width:0;font-size:.95rem;';
for(let i=pts.length-1;i>=0;i--){
 const p=pts[i];
 pointSelectUx360.add(new Option(p.date.replaceAll('-','/'),String(i)));
}
pointLabelUx360.append(pointSelectUx360);
const pointReadoutUx360=scheduleElement037('p');pointReadoutUx360.dataset.growthPointUx360='';
pointReadoutUx360.setAttribute('role','status');
pointReadoutUx360.style.cssText='min-width:0;overflow-wrap:anywhere;font-size:.95rem;margin:.35em 0 .65em;';
const circlesUx360=[...svg.querySelectorAll('circle')];
let selectedUx360=-1;
function showPointUx360(i){
 if(!Number.isInteger(i)||i<0||i>=pts.length)return;
 if(selectedUx360>=0){circlesUx360[selectedUx360].removeAttribute('stroke');circlesUx360[selectedUx360].removeAttribute('stroke-width');}
 selectedUx360=i;pointSelectUx360.value=String(i);
 circlesUx360[i].setAttribute('stroke','#631333');circlesUx360[i].setAttribute('stroke-width','2');
 const p=pts[i];
 pointReadoutUx360.textContent=formatResult56(p.value,g.unit)+' ／ '+(p.name||'大会名未設定')+(p.pb?' ／ PB候補更新':'');
}
pointSelectUx360.onchange=()=>showPointUx360(Number(pointSelectUx360.value));
svg.onclick=e=>{
 // The SVG scales with the viewport. Convert the pointer to SVG units,
 // then choose the nearest plotted date; one point exists per day.
 const matrix=svg.getScreenCTM();if(!matrix)return;
 const pointer=svg.createSVGPoint();pointer.x=e.clientX;pointer.y=e.clientY;
 const local=pointer.matrixTransform(matrix.inverse());
 if(local.x<0||local.x>320||local.y<0||local.y>160)return;
 let nearest=0;
 for(let i=1;i<pts.length;i++)if(Math.abs(x(i)-local.x)<Math.abs(x(nearest)-local.x))nearest=i;
 showPointUx360(nearest);
};
svg.style.cursor='pointer';
const guideUx360=scheduleElement037('p','点をタップ／日付で選択');
guideUx360.style.cssText='font-size:.95rem;margin:.35em 0;overflow-wrap:anywhere;';
plot244.append(guideUx360,pointLabelUx360,pointReadoutUx360);showPointUx360(pts.length-1);
const legend244=""")
p.write_bytes(s.encode())
print(hashlib.sha256(p.read_bytes()).hexdigest())
