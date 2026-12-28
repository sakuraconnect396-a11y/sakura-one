"""Exact beta268 presentation-only chat message disclosure."""
import hashlib,sys
from pathlib import Path
d=Path(sys.argv[1]);p=d/'index.html';source=d/'chat-scoped-foreground-211.mjs'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='18e14ed78fe9223571ee1654cf471b163d02e5dbaa270d0aeba48ba3f4516de3'
assert hashlib.sha256(source.read_bytes()).hexdigest()=='1c84d9b128e7e3930a8656ac0e82f04a3152e25af3a08dd0278ef0b0eeb7cc68'
x=p.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a[:100],x.count(a));x=x.replace(a,b)
rep("import('./chat-scoped-foreground-211.mjs')","import('./chat-scoped-foreground-269.mjs')")
rep('</style><style id="recordsChatFix162">','''</style><style id="chatBodyDisclosure269">
#cloud20 #scopedChatV1 .chatMessage161 details.chatBody269{margin:8px 0;padding:0;min-width:0;background:transparent;border:0}
#cloud20 #scopedChatV1 .chatBody269>summary{display:block;min-height:44px;padding:8px 10px;box-sizing:border-box;border:1px solid #e5c5d6;border-radius:10px;background:#fae7f0;color:#84244b;list-style:none;overflow-wrap:anywhere;cursor:pointer}
#cloud20 #scopedChatV1 .chatBody269>summary::-webkit-details-marker{display:none}
#cloud20 #scopedChatV1 .chatBody269 .chatBodyPreview269{display:block;white-space:pre-wrap;overflow-wrap:anywhere;color:#30212a;font-size:1rem;font-weight:400;line-height:1.5;margin-bottom:6px}
#cloud20 #scopedChatV1 .chatBody269[open] .chatBodyPreview269{display:none}
#cloud20 #scopedChatV1 .chatBody269 .chatBodyLabel269{font-size:.95rem;font-weight:700}
#cloud20 #scopedChatV1 .chatBody269 .chatBodyLabel269::before{content:'▸ '}
#cloud20 #scopedChatV1 .chatBody269[open] .chatBodyLabel269::before{content:'▾ '}
#cloud20 #scopedChatV1 .chatBody269 .chatBodyFull269{padding:0 4px;margin:8px 0 0;font-size:1rem;line-height:1.55}
</style><style id="recordsChatFix162">''')
rep('更新268','更新269');p.write_text(x)
x=source.read_text()
rep('''     card.append(heading,el('p',(row.mine?'自分':row.author_label??({coach:'コーチ',athlete:'選手',parent:'保護者'})[row.author_role]??'送信者')+' ／ '+timestamp.format(new Date(row.created_at))),text);''','''     card.append(heading,el('p',(row.mine?'自分':row.author_label??({coach:'コーチ',athlete:'選手',parent:'保護者'})[row.author_role]??'送信者')+' ／ '+timestamp.format(new Date(row.created_at))));
     // Only the presentation of long messages changes; the original body and all
     // read/reply/receipt logic continue to use the original verified row.
     const lines=row.body.trim().split(/\\r\\n?|\\n/),intro=Array.from(lines.slice(0,3).join('\\n').trimEnd());
     if(lines.length>3||intro.length>100){
      const disclosure=el('details'),summary=el('summary'),preview=el('span',intro.slice(0,100).join('').trimEnd()+'…'),label=el('span','本文を読む');
      disclosure.className='chatBody269';preview.className='chatBodyPreview269';label.className='chatBodyLabel269';text.classList.add('chatBodyFull269');
      summary.append(preview,label);disclosure.append(summary,text);
      disclosure.addEventListener('toggle',()=>{label.textContent=disclosure.open?'本文を閉じる':'本文を読む';preview.hidden=disclosure.open;});
      card.append(disclosure);
     }else card.append(text);''')
(d/'chat-scoped-foreground-269.mjs').write_text(x)
