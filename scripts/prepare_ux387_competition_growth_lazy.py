"""Review only: defer competition chart DOM until explicitly opened."""
from pathlib import Path
from hashlib import sha256
import sys

p = Path(sys.argv[1]) / 'index.html'
if sha256(p.read_bytes()).hexdigest() != 'ee1de331a1db6ac8c9113200301aee4b55c66516aa5a8f97feb4aa0743c2ebaa':
    raise ValueError('Unexpected UX386 baseline; review integration first')
x = p.read_text()
old = "out.append(history);}select.onchange=draw;draw();const note=document.createElement('p');note.className='muted';note.textContent='取得範囲の公式・承認済み記録から暫定集計。"
new = """out.append(history);}
 // The collapsed chart was creating a circle/title, date option and
 // PB-history row for every eligible day before a user requested it.
 // Reuse the already-authorized rows and retain the selected point on reopen.
 let renderedUx387=false;
 const drawVisibleUx387=()=>{
  if(!section.isConnected||!section.open)return;
  draw();renderedUx387=true;
 };
 select.onchange=drawVisibleUx387;
 section.addEventListener('toggle',()=>{if(section.open&&!renderedUx387)drawVisibleUx387();});
 const note=document.createElement('p');note.className='muted';note.textContent='取得範囲の公式・承認済み記録から暫定集計。"""
if x.count(old) != 1:
    raise ValueError('Unexpected growth chart anchor')
x = x.replace(old, new)
p.write_text(x)
print(sha256(p.read_bytes()).hexdigest())
