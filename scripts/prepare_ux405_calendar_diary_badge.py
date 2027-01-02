"""Independent review: readable actual-diary count badge at larger text sizes."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if sha256(raw).hexdigest()!='990aabf981952a683818bddca31c751cecae810e7b9d23a405be5d6277437155':raise ValueError('Unexpected UX404 baseline')
s=raw.decode('utf-8')
old='#cloud20 .schedule-grid037 .log-mark92{background:#992052;color:white;border-radius:5px;padding:2px 0;line-height:1.25}'
new='#cloud20 .schedule-grid037 .log-mark92{background:#992052;color:white;border-radius:5px;padding:2px 0;line-height:1.25;font-size:max(11px,.7rem);box-sizing:border-box;max-width:100%;white-space:normal;overflow-wrap:anywhere}'
if s.count(old)!=1:raise ValueError('Ambiguous diary calendar CSS')
p.write_bytes(s.replace(old,new,1).encode('utf-8'))
print(sha256(p.read_bytes()).hexdigest())
