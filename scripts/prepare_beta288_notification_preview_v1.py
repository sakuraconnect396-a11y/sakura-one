"""Exact beta287: compact multiline notification preview, retain complete text."""
import hashlib,sys
from pathlib import Path
root=Path(sys.argv[1]);p=root/'index.html';old=root/'parent-inbox-237.mjs'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='cb4fbf796e7382cba24b066ca7d6867fe232cca4ff69c0ea57e6772c78fa831b'
assert hashlib.sha256(old.read_bytes()).hexdigest()=='5ec836c7f8848e54a9e51d79affaac6f7ce141c8285a1c462f8198e687554fe1'
x=old.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a[:100],x.count(a))
 x=x.replace(a,b)
rep('      .notice-inbox-v124 .notice-card-v124:has(details[open])>p[data-notice-preview237]', '''      .notice-inbox-v124 .notice-card-v124>p[data-notice-preview237]:not([hidden]){display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:3;overflow:hidden;overflow-wrap:anywhere}
      .notice-inbox-v124 .notice-card-v124:has(details[open])>p[data-notice-preview237]''')
rep("""      if(body.length>180){
        const preview=append(card,'p',body.slice(0,180)+'…');""","""      const lines=body.split(/\\r\\n?|\\n/),intro=Array.from(lines.slice(0,3).join('\\n'));
      if(lines.length>3||intro.length>100){
        const preview=append(card,'p',intro.slice(0,100).join('').trimEnd()+'…');""")
(root/'parent-inbox-288.mjs').write_text(x)
x=p.read_text()
rep('./parent-inbox-237.mjs','./parent-inbox-288.mjs')
rep('更新287','更新288')
p.write_text(x)
