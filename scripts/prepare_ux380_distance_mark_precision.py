"""Review-only: display all three accepted fractional digits of distance/height records."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
if sha256(p.read_bytes()).hexdigest()!='7b407172ae3287d477dbb67c5f4768851ea6567312e259100e7d5ed344b2d1b7':
 raise ValueError('Unexpected UX379 baseline; review integration first')
x=p.read_text()
a=" return unit==='meters'?n.toFixed(2)+' m':n+' 点';"
b=""" // The existing record/goal inputs accept up to three decimal places.
 // Preserve that precision when present, retaining two places for ordinary marks.
 return unit==='meters'?n.toFixed(3).replace(/0$/,'')+' m':n+' 点';"""
if x.count(a)!=1:raise ValueError('Unexpected mark formatter anchor')
p.write_text(x.replace(a,b))
print(sha256(p.read_bytes()).hexdigest())
