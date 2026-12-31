"""Review only: allow critical holiday/cancellation labels to honor text scale."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
if hashlib.sha256(p.read_bytes()).hexdigest()!='427fc9f68a132eb2aea20497a4bdb72b08d96765390ebe4fa35a5ee95b403758':raise ValueError('Unexpected UX371 baseline')
s=p.read_text()
def patch(old,new):
 global s
 if s.count(old)!=1:raise ValueError('Ambiguous calendar state CSS')
 s=s.replace(old,new,1)
patch('#seasonSchedule037 .meetDay187{display:block;font-size:11px;line-height:1.15;font-weight:700;color:#a63140}', '#seasonSchedule037 .meetDay187{display:block;font-size:max(10px,.7rem);line-height:1.2;font-weight:700;color:#a63140;max-width:100%;overflow-wrap:anywhere;white-space:normal}')
patch('@media(max-width:390px){#seasonSchedule037 .meetDay187{font-size:10px;letter-spacing:-.2px}}','@media(max-width:390px){#seasonSchedule037 .meetDay187{letter-spacing:normal}}')
patch('#seasonSchedule037 [data-break] small.break-label100{display:block;font-size:11px;font-weight:700;line-height:1.4}', '#seasonSchedule037 [data-break] small.break-label100{display:block;font-size:max(11px,.7rem);font-weight:700;line-height:1.25;box-sizing:border-box;max-width:100%;overflow-wrap:anywhere;white-space:normal}')
patch('font-size:clamp(11px,.72rem,15px);line-height:1.25;overflow-wrap:anywhere;white-space:normal','font-size:max(11px,.72rem);line-height:1.25;overflow-wrap:anywhere;white-space:normal')
patch('.break-label100{background:#ffebc5;color:#823700;border-radius:4px;padding:1px 2px}', '.break-label100{background:#ffebc5;color:#823700;border-radius:4px;padding:1px 0}')
p.write_text(s)
print(hashlib.sha256(p.read_bytes()).hexdigest())
