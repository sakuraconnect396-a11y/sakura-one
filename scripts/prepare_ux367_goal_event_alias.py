"""Review only: reuse existing competition-event normalization for development comparisons."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if hashlib.sha256(raw).hexdigest()!='404721a502d8ad588a1546918145c741d77fe5b09750ab7bb07464fb3a3308de':
 raise ValueError('Unexpected UX366 baseline')
s=raw.decode()
old=""" const matching=records.filter(r=>r.event.trim().toLowerCase()===entry.event.trim().toLowerCase()&&r.result_unit===entry.unit&&"""
new=""" // Match the same recognized event spellings as PB and competition history.
 // Keep the existing case-insensitive literal fallback for custom events,
 // and never combine units, track/road, or distinct disciplines.
 const eventKeyUx367=resultEventGroup191(entry.event,entry.unit).toLowerCase();
 const matching=records.filter(r=>r.result_unit===entry.unit&&resultEventGroup191(r.event,r.result_unit).toLowerCase()===eventKeyUx367&&"""
if s.count(old)!=1:raise ValueError('Ambiguous development event anchor')
p.write_text(s.replace(old,new,1))
print(hashlib.sha256(p.read_bytes()).hexdigest())
