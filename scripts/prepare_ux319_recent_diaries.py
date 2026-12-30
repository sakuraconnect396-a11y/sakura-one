"""Review-only coach dashboard recent diary preview; exact UX318 only."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
if hashlib.sha256(p.read_bytes()).hexdigest()!='ef8d1fe41cc9dee848a6b6838e6b1708ab106faa95d7893cbf262d4a9849a412':
 raise ValueError('Unexpected base; review current source before integration')
x=p.read_text()
def replace(a,b):
 global x
 if x.count(a)!=1:raise ValueError(('Unexpected anchor count',x.count(a),a[:80]))
 x=x.replace(a,b)
replace('#cloud20 .recent-diary-menu136{display:block;color:#574a54;font-weight:500;margin-top:3px;overflow-wrap:anywhere}',
 '#cloud20 .recent-diary-menu136{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden;line-height:1.4;max-height:2.8em;color:#574a54;font-weight:500;margin-top:3px;overflow-wrap:anywhere;white-space:normal}')
replace("件を表示。確認済み・未確認の区別ではありません。","件。タップで全文を確認（確認済み・未確認の区別なし）。")
p.write_text(x)
print(hashlib.sha256(p.read_bytes()).hexdigest())
