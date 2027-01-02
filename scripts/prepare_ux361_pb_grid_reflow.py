"""Review-only: keep complete PB times readable without breaking digits."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if hashlib.sha256(raw).hexdigest()!='10c7e63950483ef5349409f10318e99fda436a89addabd339f6e56cceca6da97':
 raise ValueError('Unexpected UX360 baseline')
s=raw.decode()
old='.pb145-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;min-width:0}'
new='''/* The two-column PB overview should reflow when the device text grows,
   not divide the digits of an hours/minutes/seconds record. Keep at most
   two columns; exceptionally long text may still wrap rather than overflow. */
.pb145-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,max(10rem,calc((100% - 8px)/2))),1fr));gap:8px;min-width:0}'''
if s.count(old)!=1:raise ValueError('Ambiguous PB grid anchor')
p.write_bytes(s.replace(old,new,1).encode())
print(hashlib.sha256(p.read_bytes()).hexdigest())
