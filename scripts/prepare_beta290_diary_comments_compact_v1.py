"""Exact beta289: compact the existing athlete unread diary comment list."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='ae7a9077681b16764d2b13c26d1e0985be19692903ae17f4d82f7d48e9bc4b58'
x=p.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a[:100],x.count(a))
 x=x.replace(a,b)
rep('let items=[],limited=false;\n function draw(){','let items=[],limited=false,extraUnread290=0,displayLimit290=10;\n function draw(){')
rep("const text=limited?'新着 '+unread.length+'件以上（更新で残りを確認）'","const text=limited?'新着 '+(unread.length+extraUnread290)+'件以上（更新で残りを確認）'")
rep('for(const {a,row} of unread){','for(const {a,row} of unread.slice(0,displayLimit290)){')
rep("if(!unread.length)list.append(scheduleElement037('p','過去のコメントは各練習日誌から確認できます。'));","""if(unread.length>10){
   const count=scheduleElement037('p',Math.min(displayLimit290,unread.length)+' / '+unread.length+'件を表示');count.setAttribute('role','status');
   list.append(count);
   if(unread.length>displayLimit290){
    const more=scheduleButton037('さらに50件を表示',()=>{
     if(!alive())return;
     const next=displayLimit290;displayLimit290+=50;draw();
     list.querySelectorAll('button')[next]?.focus({preventScroll:true});
    });
    more.style.minHeight='44px';list.append(more);
   }
  }
  if(!unread.length)list.append(scheduleElement037('p',limited?'残りの未読はコメントを更新して確認してください。':'過去のコメントは各練習日誌から確認できます。'));""")
rep('limited=result.some(v=>v.rows.length>100);items=','extraUnread290=result.filter(v=>v.rows.length>100).length;limited=extraUnread290>0;items=')
rep('更新289','更新290')
p.write_text(x)
