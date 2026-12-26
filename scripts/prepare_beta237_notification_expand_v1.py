"""Exact beta236 -> beta237: long notices are readable without repeating the preview."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1]);p=root/'index.html';old=root/'parent-inbox-212.mjs'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='73e59b521cbfd194343ae27a897b8c900dbb51f065b58cf9be52616c75cfefa8'
assert hashlib.sha256(old.read_bytes()).hexdigest()=='68b5b3e29ca2940b19ebacbd32766e12e562bb819eb6d310ce01476e6e24579c'
def rep(s,a,b):
 assert s.count(a)==1,(a[:100],s.count(a));return s.replace(a,b)
page=p.read_text()
page=rep(page,'（更新236）','（更新237）')
page=rep(page,"import('./parent-inbox-212.mjs')","import('./parent-inbox-237.mjs')")
page=rep(page," let rows=[],nextExpected=null,moreLoading=false,render;"," let rows=[],nextExpected=null,moreLoading=false,render;\n // Expanded bodies are local to this verified list, never persisted across reload or account.\n const expandedNotices237=new Set();")
page=rep(page,"noticeGeneration48++;rows=[];nextExpected=null;moreLoading=false;count.textContent='';","noticeGeneration48++;rows=[];nextExpected=null;moreLoading=false;expandedNotices237.clear();count.textContent='';")
page=rep(page,"{kind:'ready',rows,focusId,focusMore,unreadOnly:parentInboxFilterV1.unreadOnly","{kind:'ready',rows,focusId,focusMore,expandedNotices237,unreadOnly:parentInboxFilterV1.unreadOnly")
s=old.read_text()
s=rep(s,"""        append(card,'p',body.slice(0,180)+'…').style.whiteSpace='pre-wrap';
        const detail=append(card,'details'),summary=append(detail,'summary','全文を読む');
        summary.style.minHeight='44px';summary.setAttribute('aria-label','全文を読む：'+row.title);
        append(detail,'p',body).style.whiteSpace='pre-wrap';""","""        const preview=append(card,'p',body.slice(0,180)+'…');
        preview.style.whiteSpace='pre-wrap';preview.dataset.noticePreview237='';
        const detail=append(card,'details'),summary=append(detail,'summary','全文を読む');
        summary.style.minHeight='44px';
        append(detail,'p',body).style.whiteSpace='pre-wrap';
        // Only the current list's expansion state is retained, not text or identity
        // in browser storage. Do not copy old cards across a new fetch/denial.
        const expanded=state.expandedNotices237;
        detail.open=expanded?.has(row.id)===true;
        const sync=()=>{
          if(!root.contains(detail))return;
          preview.hidden=detail.open;
          const label=detail.open?'全文を閉じる':'全文を読む';
          summary.textContent=label;summary.setAttribute('aria-label',label+'：'+row.title);
          if(expanded){if(detail.open)expanded.add(row.id);else expanded.delete(row.id);}
        };
        sync();detail.ontoggle=sync;""")
# Keep native details state immediately synchronized even before toggle dispatch.
s=rep(s,"      .notice-inbox-v124 .notice-card-v124 details{margin:0;padding:0;background:transparent;border:none;box-shadow:none}","      .notice-inbox-v124 .notice-card-v124 details{margin:0;padding:0;background:transparent;border:none;box-shadow:none}\n      .notice-inbox-v124 .notice-card-v124:has(details[open])>p[data-notice-preview237],.notice-inbox-v124 [data-notice-preview237][hidden]{display:none!important}")
s=rep(s,'overflow-wrap:anywhere;background:#fff;min-width:0','overflow-wrap:anywhere;background:#fff8fb;min-width:0')
s=rep(s,'border-left:4px solid #b00052;background:#fff5f9','border-left:4px solid #b00052;background:#ffedf5')
(root/'parent-inbox-237.mjs').write_text(s);p.write_text(page)
