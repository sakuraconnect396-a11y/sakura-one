"""Review only: delayed receipt must not interrupt reading another notification."""
import hashlib,sys
from pathlib import Path
root=Path(sys.argv[1]);index=root/'index.html';module=root/'parent-inbox-ux316.mjs';dest=root/'parent-inbox-ux368.mjs'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if digest(index)!='541e988c8710a8c975a04725ff0a0a9937cabb8107db215b181cb905c3837f19' or digest(module)!='21e5bfbe0f2653f1c3035dd571981c5a8acbd0d92c1f51eddd80943863aaaec4' or dest.exists():
 raise ValueError('Unexpected UX367 baseline')
def patch(s,old,new):
 if s.count(old)!=1:raise ValueError('Ambiguous receipt anchor: '+old[:100])
 return s.replace(old,new,1)
s=index.read_text();m=module.read_text()
s=patch(s,"import('./parent-inbox-ux316.mjs')","import('./parent-inbox-ux368.mjs')")
s=patch(s," async function mark(id,stillVisible){",""" // Preserve the current notice position if an earlier receipt finishes
 // after the reader has scrolled on. Only the freshly verified list is drawn.
 function redrawNoticeViewportUx368(){
  const all=[...root.querySelectorAll('article.notice-card-v124')];
  const oldY=window.scrollY;
  const anchor=all.map((node,index)=>({node,index,rect:node.getBoundingClientRect()}))
   .find(({node,rect})=>!node.hidden&&rect.bottom>0&&rect.top<innerHeight);
  draw();
  const next=anchor&&root.querySelectorAll('article.notice-card-v124')[anchor.index];
  if(next&&!next.hidden)window.scrollBy(0,next.getBoundingClientRect().top-anchor.rect.top);
  else window.scrollTo(0,oldY);
 }
 async function mark(id,stillVisible,headingVisibleUx368=()=>true){""")
s=patch(s,"""   draw(parentInboxFilterV1.unreadOnly&&!keepOpen?(nextUnread?.id||null):id,parentInboxFilterV1.unreadOnly&&!keepOpen&&!nextUnread);return true;""","""   if(headingVisibleUx368())draw(parentInboxFilterV1.unreadOnly&&!keepOpen?(nextUnread?.id||null):id,parentInboxFilterV1.unreadOnly&&!keepOpen&&!nextUnread);
   else redrawNoticeViewportUx368();
   return true;""")
m=patch(m,"""    button.onclick=async()=>{
      if(button.disabled||!root.contains(button))return;""","""    const headingVisibleUx368=()=>{
      if(!root.contains(heading)||card.hidden)return false;
      const rect=heading.getBoundingClientRect();
      return rect.bottom>0&&rect.top<root.ownerDocument.defaultView.innerHeight;
    };
    const receiptStatusUx368=text=>{
      if(headingVisibleUx368()){result.textContent=text;result.focus();return;}
      const win=root.ownerDocument.defaultView;
      const anchor=[...root.querySelectorAll('article.notice-card-v124')]
       .find(node=>{const rect=node.getBoundingClientRect();return !node.hidden&&rect.bottom>0&&rect.top<win.innerHeight;});
      const top=anchor?.getBoundingClientRect().top;
      result.textContent=text;
      if(anchor)win.scrollBy(0,anchor.getBoundingClientRect().top-top);
    };
    button.onclick=async()=>{
      if(button.disabled||!root.contains(button))return;""")
m=patch(m,"mark(row.id,()=>root.contains(button))","mark(row.id,()=>root.contains(button),headingVisibleUx368)")
# Both warning paths keep the lock, adjusting only the actual anchor displacement.
m=patch(m,"""          result.textContent='登録中の通知です。「通知を読み直す」で確認してください。';
          result.focus();""","""          receiptStatusUx368('登録中の通知です。「通知を読み直す」で確認してください。');""")
m=patch(m,"""        result.textContent='既読にできたか確認できません。「通知を読み直す」で確認してください。';
        result.focus();""","""        receiptStatusUx368('既読にできたか確認できません。「通知を読み直す」で確認してください。');""")
dest.write_text(m);index.write_text(s)
print(digest(index),digest(dest))
