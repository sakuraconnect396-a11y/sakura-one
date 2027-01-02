"""Review only: carry compatible weekday choices across course changes in all three roles."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if hashlib.sha256(raw).hexdigest()!='9bc4ec907d3b638b6400d2300c2b14740f2301c33798862076b722ff6151e74d':
 raise ValueError('Unexpected UX364 baseline')
s=raw.decode()
def patch(old,new):
 global s
 if s.count(old)!=1:raise ValueError('Ambiguous weekday anchor: '+old[:70])
 s=s.replace(old,new,1)
patch('function familyWeek90(view,team,person,people,coach,current,draw,closed,sites105){','''// Each mounted form remembers only its own weekday selections. Never choose
// an arbitrary weekly day when changing from a multi-day free course.
function weekCourseDraftUx365(initial,initialMask,allowed){
 const drafts=new Map();
 if(initial==='weekly'||initial==='free')drafts.set(initial,(initialMask||0)&allowed);
 let previous=null;
 return (next,fieldset)=>{
  const mask=[...fieldset.querySelectorAll('input:checked:not(:disabled)')].reduce((value,b)=>value|Number(b.value),0)&allowed;
  if(previous==='weekly'||previous==='free')drafts.set(previous,mask);
  previous=next;
  if(next!=='weekly'&&next!=='free')return 0;
  const selected=(drafts.has(next)?drafts.get(next):mask)&allowed;
  return next==='weekly'&&(selected&(selected-1))?0:selected;
 };
}
function familyWeek90(view,team,person,people,coach,current,draw,closed,sites105){''')
patch('''  const render=()=>{
   days.replaceChildren(hint);days.hidden=!course.select.value;''','''  const courseDraftUx365=weekCourseDraftUx365(week?.course,week?.days,allowed);
  const render=()=>{
   const selectedUx365=courseDraftUx365(course.select.value,days);
   days.replaceChildren(hint);days.hidden=!course.select.value;''')
patch("b.checked=!b.disabled&&week?.course===course.select.value&&Boolean(week.days&(1<<i));","b.checked=!b.disabled&&Boolean(selectedUx365&(1<<i));")
patch('''  function renderDays(){
   days.replaceChildren(hint);days.hidden=!course.select.value;''','''  const courseDraftUx365=weekCourseDraftUx365(actual?.course,actual?.days,allowed);
  function renderDays(){
   const selectedUx365=courseDraftUx365(course.select.value,days);
   days.replaceChildren(hint);days.hidden=!course.select.value;''')
patch("b.checked=!b.disabled&&actual?.course===course.select.value&&Boolean(actual.days&(1<<i));","b.checked=!b.disabled&&Boolean(selectedUx365&(1<<i));")
p.write_text(s)
print(hashlib.sha256(p.read_bytes()).hexdigest())
