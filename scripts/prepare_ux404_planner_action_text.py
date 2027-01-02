"""Review only: let existing planner action labels follow the chosen text size."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if sha256(raw).hexdigest()!='6da01d77a9c08d7dc8a81f195092b55ebd0b3423b6eeed3fe4832d0261a8b9ca':
    raise ValueError('Unexpected UX403 baseline')
s=raw.decode('utf-8')
def patch(old,new):
    global s
    if s.count(old)!=1:raise ValueError('Ambiguous planner action CSS')
    s=s.replace(old,new,1)
patch('#cloud20 .extras120{grid-template-columns:1.2fr .85fr 1fr}',
      '#cloud20 .extras120{grid-template-columns:repeat(auto-fit,minmax(min(100%,5.25rem),1fr));align-items:stretch}')
patch('#cloud20 .tools120 button{min-height:62px;border:1px solid #ecc3d4;border-radius:14px}',
      '#cloud20 .tools120 button{min-height:62px;border:1px solid #ecc3d4;border-radius:14px;font-size:max(14px,.875rem);min-width:0;white-space:normal;overflow-wrap:anywhere;height:100%}')
patch('#cloud20 .extras120 button{font-size:13px}',
      '#cloud20 .extras120 button{font-size:max(13px,.8125rem);min-width:0;white-space:normal;overflow-wrap:anywhere}')
p.write_bytes(s.encode('utf-8'))
print(sha256(p.read_bytes()).hexdigest())
