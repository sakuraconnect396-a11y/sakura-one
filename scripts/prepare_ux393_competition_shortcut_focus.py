"""Do not let deferred competition navigation steal an already-engaged focus."""
from pathlib import Path
from hashlib import sha256
import sys

p=Path(sys.argv[1])/'index.html'
if sha256(p.read_bytes()).hexdigest()!='05b405fc0ca20bf557f7dea1c83e9a74ad12350b662dd23238ca674d7a04f9cf':
    raise ValueError('Unexpected UX392 baseline; review integration first')
s=p.read_text()
def replace(old,new):
    global s
    if s.count(old)!=1:
        raise ValueError('Unexpected competition focus anchor')
    s=s.replace(old,new,1)
replace("requestAnimationFrame(()=>{if(current()&&detail.isConnected&&detail.open){detail.firstElementChild.focus({preventScroll:true});detail.scrollIntoView({block:'start'});}});",
"""requestAnimationFrame(()=>{
   if(!current()||!detail.isConnected||!detail.open)return;
   // A fast tap may already have moved the focus into the destination.
   // Keep that interaction instead of focusing/scolling the overview again.
   if(detail.contains(document.activeElement)&&document.activeElement!==detail.firstElementChild)return;
   detail.firstElementChild.focus({preventScroll:true});detail.scrollIntoView({block:'start'});
  });""".replace('scolling','scrolling'))
replace("""    if(!current()||!entry?.open)return;
    const verify=entry.querySelector('form button[type=button]');""",
"""    if(!current()||!entry?.open)return;
    // Only the initial overview/entry heading may be moved by this second
    // navigation callback. A field or other control already focused by
    // the user must keep focus (including a pending receipt button).
    if(d.contains(document.activeElement)&&![d.firstElementChild,entry.firstElementChild].includes(document.activeElement))return;
    const verify=entry.querySelector('form button[type=button]');""")
replace("requestAnimationFrame(()=>{if(session===token&&owner===uid&&revision===authRevision&&teamSelect.value===team&&$('manage45').dataset.cloudTab==='records'&&panel.open&&!panel.hidden){panel.querySelector('summary').focus({preventScroll:true});panel.scrollIntoView({block:'start'});}});",
"""requestAnimationFrame(()=>{
  if(session!==token||owner!==uid||revision!==authRevision||teamSelect.value!==team||$('manage45').dataset.cloudTab!=='records'||!panel.open||panel.hidden)return;
  const summary=panel.querySelector('summary');
  if(panel.contains(document.activeElement)&&document.activeElement!==summary)return;
  summary.focus({preventScroll:true});panel.scrollIntoView({block:'start'});
 });""")
p.write_text(s)
print(sha256(p.read_bytes()).hexdigest())
