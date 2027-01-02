"""Review only: retain authorized family calendar cells during local selection."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if hashlib.sha256(raw).hexdigest()!='fa54b340ea885f32e3e823fea030925adff75a9c432e6a832c499f75765e4ff5':
 raise ValueError('Unexpected UX365 baseline')
s=raw.decode()
def patch(old,new):
 global s
 if s.count(old)!=1:raise ValueError('Ambiguous calendar anchor: '+old[:70])
 s=s.replace(old,new,1)
patch("   const noEvents=document.createElement('p');noEvents.setAttribute('role','status');root.append(noEvents);","""   // A mounted attendance view has immutable event previews and venue names.
   // Only period, venue or authorized menu response changes require rebuilding
   // its month/week cells. A selected day changes the pressed state, not content.
   let calendarRenderKeyUx366='';
   const noEvents=document.createElement('p');noEvents.setAttribute('role','status');root.append(noEvents);""")
patch("""     renderFamilyDaysV1(grid,range,period,forms.filter(([,id])=>matchesVenue(id)).map(([, ,event])=>event),today,selectedDay,day=>{selectedDay=selectedDay===day?'':day;filter(day);},range.join('/')===menuKey?menus:[],names);
     if(focusDay)Array.from(grid.querySelectorAll('button')).find(el=>el.dataset.familyDay===focusDay)?.focus();""","""     const keyUx366=JSON.stringify([range,period,venueFilter,menuSequence,menuKey,menuState]);
     if(calendarRenderKeyUx366!==keyUx366){
      renderFamilyDaysV1(grid,range,period,forms.filter(([,id])=>matchesVenue(id)).map(([, ,event])=>event),today,selectedDay,day=>{if(current()){selectedDay=selectedDay===day?'':day;filter(day);}},range.join('/')===menuKey?menus:[],names);
      calendarRenderKeyUx366=keyUx366;
     }else for(const button of grid.querySelectorAll('button[data-family-day]')){
      const pressed=String(button.dataset.familyDay===selectedDay);
      if(button.getAttribute('aria-pressed')!==pressed)button.setAttribute('aria-pressed',pressed);
     }
     if(focusDay){const button=Array.from(grid.querySelectorAll('button')).find(el=>el.dataset.familyDay===focusDay);if(button&&document.activeElement!==button)button.focus();}""")
p.write_text(s)
print(hashlib.sha256(p.read_bytes()).hexdigest())
