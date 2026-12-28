"""Distinguish setup guidance from unread state; use existing exact receipt APIs."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1])
def source(name,sha):
 p=root/name
 assert hashlib.sha256(p.read_bytes()).hexdigest()==sha
 return p,p.read_text()
def replace(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b)
p,s=source('index.html','568130c1975d1ac5a4d16f70859b4f38693f409792c0ff0fd2e12b9d5d17b198')
s=replace(s,'badge.hidden=other.hidden=!total;', 'badge.hidden=other.hidden=true; // Setup is an action, not an unread notification.')
s=replace(s,'通い方・通う曜日を保存すると、赤いマークが消えます。','通い方・通う曜日が未設定です。必要なときにここから設定できます。')
s=replace(s,"if(!week){const mark=scheduleElement037('span','!');mark.className='setup-mark259';mark.setAttribute('aria-hidden','true');summary.append(' ',mark);}","// The existing text '設定必須' is sufficient; do not mix it with unread badges.")
s=replace(s,'#cloud20 #setupAttention259{background:#fff0f3;border:1px solid #ce6c80;', '#cloud20 #setupAttention259{background:#fff8e8;border:1px solid #d9b46c;')
s=replace(s,'#cloud20 #setupAttention259 h2{font-size:1.05rem;color:#931c38;', '#cloud20 #setupAttention259 h2{font-size:1.05rem;color:#704b16;')
s=replace(s,"if(read(comment)){commentPending133.delete(pendingKey);row.feedback_receipts_040=comment.feedback_receipts_040;draw();}", """if(read(comment)){commentPending133.delete(pendingKey);row.feedback_receipts_040=comment.feedback_receipts_040;draw();}
   else if(current()&&!commentPending133.has(pendingKey))mark.click(); // The exact diary and comment are displayed.""")
s=replace(s,"import('./parent-inbox-288.mjs')","import('./parent-inbox-307.mjs')")
s=replace(s,"import('./chat-scoped-foreground-269.mjs')","import('./chat-scoped-foreground-307.mjs')")
s=replace(s,"   await request('/rest/v1/rpc/mark_notification_read',{method:'POST',body:JSON.stringify({p_notification_id:id})});","""   try{await request('/rest/v1/rpc/mark_notification_read',{method:'POST',body:JSON.stringify({p_notification_id:id})});}
   catch(error){if(error?.isAccessError)throw error;/* Lost acknowledgement: read back, never send again. */}""")
s=replace(s,"draw(parentInboxFilterV1.unreadOnly?(nextUnread?.id||null):id,parentInboxFilterV1.unreadOnly&&!nextUnread);return true;","""const keepOpen=expandedNotices237.has(id);
   draw(parentInboxFilterV1.unreadOnly&&!keepOpen?(nextUnread?.id||null):id,parentInboxFilterV1.unreadOnly&&!keepOpen&&!nextUnread);return true;""")
s=replace(s,'更新306','更新307')
p.write_text(s)
p,s=source('parent-inbox-288.mjs','2d380525ccae82f7474f1aff66994b73a9da92e30294c8c653e775892b4685a2')
s=replace(s,"for(const {row,card} of cards)card.hidden=filter.checked&&!!row.read_at;","for(const {row,card} of cards)card.hidden=filter.checked&&!!row.read_at&&!state.expandedNotices237?.has(row.id);")
s=replace(s,"if(expanded){if(detail.open)expanded.add(row.id);else expanded.delete(row.id);}","if(expanded){if(detail.open)expanded.add(row.id);else expanded.delete(row.id);}if(!detail.open&&row.read_at)applyFilter?.();")
s=replace(s,"if(state.focusId===row.id&&(!filter?.checked||!row.read_at))focusHeading=heading;","if(state.focusId===row.id&&(!filter?.checked||!row.read_at||state.expandedNotices237?.has(row.id)))focusHeading=heading;")
s=replace(s,'    if(row.body){','    let fullDetail307=null,shortBody307=null;\n    if(row.body){')
s=replace(s,"const detail=append(card,'details'),summary=append(detail,'summary','全文を読む');","const detail=append(card,'details'),summary=append(detail,'summary','全文を読む');fullDetail307=detail;")
s=replace(s,"}else append(card,'p',body).style.whiteSpace='pre-wrap';","}else {shortBody307=append(card,'p',body);shortBody307.style.whiteSpace='pre-wrap';}")
s=replace(s,"    };\n  }\n  applyFilter?.();", """    };
    // A user opening the actual body is the read gesture. A restored open
    // disclosure or merely loading the list must not write receipts.
    if(fullDetail307){
      const detail=fullDetail307;
      detail.querySelector('summary').addEventListener('click',()=>{
        if(detail.open)return;
        requestAnimationFrame(()=>{if(root.contains(detail)&&detail.open&&!card.hidden&&!button.disabled)button.click();});
      });
    }else{
      // Short notices already show the complete body; tapping the title or
      // the text confirms that specific notice, with the accessible button
      // retained for keyboard users and retries.
      for(const target of [heading,shortBody307].filter(Boolean)){
        target.style.cursor='pointer';
        target.addEventListener('click',()=>{if(!card.hidden&&!button.disabled)button.click();});
      }
    }
  }
  applyFilter?.();""")
(root/'parent-inbox-307.mjs').write_text(s)
p,s=source('chat-scoped-foreground-269.mjs','6ba8d9fb049f4d2cfa41464e2703fe2686d0f37c18980963f030caa7347ec8c4')
s=replace(s,'  function updateReadButtons(){','''  const viewed307=new Set();
  function viewedMessage307(id){
   if(!current()||!readControls.get(id)?.card.isConnected)return;
   viewed307.add(id);drainViewed307();
  }
  function drainViewed307(){
   if(!current()||readBusy||inboxLoading||unconfirmedRead||!viewed307.size)return;
   const ids=[...viewed307].filter(id=>{const item=readControls.get(id);return item?.visible&&item.unread&&item.card.isConnected;}).slice(0,30);
   viewed307.clear();
   if(ids.length)void markRead(ids);
  }
  function updateReadButtons(){''')
s=replace(s,'   checkRead.disabled=readBusy||inboxLoading;', '   checkRead.disabled=readBusy||inboxLoading;\n   if(!pendingRead&&viewed307.size)queueMicrotask(drainViewed307);')
s=replace(s,'if(!append){draftInfo206.hidden=true;', 'if(!append){viewed307.clear();draftInfo206.hidden=true;')
s=replace(s,"     if(lines.length>3||intro.length>100){","     let fullDetail307=null;\n     if(lines.length>3||intro.length>100){")
s=replace(s,"      disclosure.className='chatBody269';","      fullDetail307=disclosure;disclosure.className='chatBody269';")
s=replace(s,"      readControls.set(row.id,{card,badge,button:mark,unread:false,visible:false});","""      readControls.set(row.id,{card,badge,button:mark,unread:false,visible:false});
      if(fullDetail307){
       const detail=fullDetail307;
       detail.querySelector('summary').addEventListener('click',()=>{
        if(detail.open)return;
        requestAnimationFrame(()=>{if(detail.open&&card.isConnected)viewedMessage307(row.id);});
       });
      }else{
       text.style.cursor='pointer';heading.style.cursor='pointer';
       for(const target of [text,heading])target.addEventListener('click',()=>viewedMessage307(row.id));
      }""")
(root/'chat-scoped-foreground-307.mjs').write_text(s)
