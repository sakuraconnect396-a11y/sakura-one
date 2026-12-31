"""Review only: retain injury recovery-status filter while changing date or retrying."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
if hashlib.sha256(p.read_bytes()).hexdigest()!='c952869565c37973180edb8a0d7119786998bbf75ef779bc3d8477a9e1a9a7ea':
 raise ValueError('Unexpected UX372 baseline')
s=p.read_text()
old="injuryStatus.select.disabled=true;injuryStatus.select.value='all';injuryCount.textContent='';injuryList.replaceChildren();"
new="injuryStatus.select.disabled=true;injuryCount.textContent='';injuryList.replaceChildren();"
if s.count(old)!=1:raise ValueError('Ambiguous injury date reset')
p.write_text(s.replace(old,new,1))
print(hashlib.sha256(p.read_bytes()).hexdigest())
