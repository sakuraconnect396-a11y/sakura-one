"""Review only: scale draft/published status labels with mobile text size."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if sha256(raw).hexdigest()!='afb37cb1bb508f78d80f6217291c70858655b4791b88eb83ca947c9574f22e8d':
    raise ValueError('Unexpected UX402 baseline')
s=raw.decode('utf-8')
def patch(old,new):
    global s
    if s.count(old)!=1:raise ValueError('Ambiguous planner status CSS')
    s=s.replace(old,new,1)
patch('#cloud20 .private120,#cloud20 .live120{display:inline-block;border-radius:7px;padding:3px 7px;font-size:13px;font-weight:700;background:#fff1cf;color:#754200}',
      '#cloud20 .private120,#cloud20 .live120{display:inline-block;border-radius:7px;padding:3px 7px;font-size:max(13px,.8rem);line-height:1.25;box-sizing:border-box;max-width:100%;overflow-wrap:anywhere;white-space:normal;font-weight:700;background:#fff1cf;color:#754200}')
patch('#cloud20 .draftMark120{display:block;font-size:10px;font-weight:bold;background:#fff1cf;color:#754200;border-radius:4px}',
      '#cloud20 .draftMark120{display:block;font-size:max(10px,.7rem);line-height:1.2;box-sizing:border-box;max-width:100%;overflow-wrap:anywhere;white-space:normal;font-weight:bold;background:#fff1cf;color:#754200;border-radius:4px}')
p.write_bytes(s.encode('utf-8'))
print(sha256(p.read_bytes()).hexdigest())
