"""Review-only: darken cancellation legend text without changing the orange marker."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
if sha256(p.read_bytes()).hexdigest()!='7893b8996b9975670a370a46f3af165fb32b96930c30448a92d9493a0dae9bf8':
 raise ValueError('Unexpected UX378 baseline; review integration first')
x=p.read_text()
a="   const label=scheduleElement037('span',kind==='closure'?'休業・中止':name);label.style.color=color;legend.append(label);"
b="""   const label=scheduleElement037('span',kind==='closure'?'休業・中止':name);
   // Keep the existing orange calendar marker; use a darker orange for small legend text.
   label.style.color=kind==='closure'?'#94510a':color;legend.append(label);"""
if x.count(a)!=1:raise ValueError('Unexpected calendar legend anchor')
p.write_text(x.replace(a,b))
print(sha256(p.read_bytes()).hexdigest())
