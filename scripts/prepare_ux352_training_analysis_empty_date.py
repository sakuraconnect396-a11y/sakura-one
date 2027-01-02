"""Clear stale load analysis when the selected end date is empty."""
from pathlib import Path
from hashlib import sha256
import sys

p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if sha256(raw).hexdigest()!='40664a0ff04b8c886bde7ed33200fa16ce023b9d74d5ec73674f4a3c8b56db93':
 raise ValueError('Unexpected UX351 baseline; review integration first')
x=raw.decode()
def one(a,b):
 global x
 if x.count(a)!=1:raise ValueError('Unexpected analysis anchor '+a[:80])
 x=x.replace(a,b,1)
one(' controls.append(period.wrap,scope.wrap,end,from,refresh);',""" controls.append(period.wrap,scope.wrap,end,from);
 const dateMessage=scheduleElement037('p');dateMessage.setAttribute('role','status');dateMessage.hidden=true;
 dateMessage.style.fontSize='1rem';dateMessage.style.fontWeight='600';
 controls.append(dateMessage,refresh);""")
one("""  if(!section.open||!current()||!endDate.value)return;
  const g=++generation,mode=period.select.value,teamScope=scope.select.value==='team';
  from.hidden=mode!=='custom';
  let a,b=endDate.value,previousStart,previousEnd;""","""  if(!section.open||!current())return;
  const g=++generation,mode=period.select.value,teamScope=scope.select.value==='team';
  from.hidden=mode!=='custom';
  // Invalidate an in-flight calculation even if the user clears the date.
  // Never retain an old day's health/load results under an empty field.
  if(!endDate.value){
   dateMessage.hidden=false;dateMessage.textContent='集計基準日を選択してください。';
   out.replaceChildren();return;
  }
  dateMessage.hidden=true;dateMessage.textContent='';
  let a,b=endDate.value,previousStart,previousEnd;""")
p.write_text(x)
print(sha256(p.read_bytes()).hexdigest())
