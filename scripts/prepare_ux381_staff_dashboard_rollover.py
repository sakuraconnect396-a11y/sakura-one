"""Review-only: recalculate JST date when refreshing the mounted staff dashboard."""
from hashlib import sha256
from pathlib import Path
import sys
p=Path(sys.argv[1])/'index.html'
if sha256(p.read_bytes()).hexdigest()!='fac989282bf4be3dea7a079534f41bcb590ed52fb860f2f138d29c99c0aacf49':
 raise ValueError('Unexpected UX380 baseline; review integration first')
x=p.read_text()
a="  const area=document.createElement('div'),day=trainingToday039();"
b="  const area=document.createElement('div');"
c="  async function loadTeam(){\n   const t=team.select.value,root=document.createElement('div');area.replaceChildren(root);root.textContent='取得中…';"
d="  async function loadTeam(){\n   // Freeze one JST date for this request, not for the entire mounted view.\n   const day=trainingToday039(),t=team.select.value,root=document.createElement('div');area.replaceChildren(root);root.textContent='取得中…';"
if x.count(a)!=1 or x.count(c)!=1:raise ValueError('Unexpected dashboard anchors')
p.write_text(x.replace(a,b).replace(c,d))
print(sha256(p.read_bytes()).hexdigest())
