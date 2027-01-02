"""Review only: show verified poll results when the first page's filter hides the row."""
import hashlib,sys
from pathlib import Path
root=Path(sys.argv[1]);index=root/'index.html';module=root/'team-notes-283.js';dest=root/'team-notes-ux370.js'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if digest(index)!='db6c84160a3cc9798b05c3a8a5d6788aff44a179af8f48d9860ed62cc57e5484' or not module.is_file() or digest(module)!='76ef3abd455403fcc3b43deb82f94af1846dd7fedbc433aba0ed6e68a1cd288b' or dest.exists():
 raise ValueError('Unexpected UX369 or poll source baseline')
def patch(s,old,new):
 if s.count(old)!=1:raise ValueError('Ambiguous poll receipt anchor')
 return s.replace(old,new,1)
s=patch(index.read_text(),'./team-notes-283.js?v=283','./team-notes-ux370.js?v=370')
m=module.read_text()
m=patch(m,"""  // An older displayed response needs fresh readback beyond the first 30 rows.
  // Traverse only the existing scoped list, from its first page; never replay writes.
  function olderReceipt238(id){""","""  // Every displayed response needs a fresh readback, including the first
  // page when the current filter will hide the newly answered/closed poll.
  // Traverse only the existing scoped list; never replay writes.
  function pollReceiptUx370(id){""")
m=patch(m,"""    if(index<30||!entry||entry.phase==='sending')return null;
    return {id,entry,remaining:Math.min(10,Math.floor(index/30)+2)};""","""    if(index<0||!entry||entry.phase==='sending')return null;
    return {id,entry,remaining:index<30?1:Math.min(10,Math.floor(index/30)+2)};""")
m=patch(m,"""    const older=[...results.querySelectorAll('[data-poll-id]')].slice(30).reverse().find(card=>{
      const entry=pollWrites.get(key(card.dataset.pollId));return entry&&entry.phase!=='sending';
    });
    load(null,null,older?olderReceipt238(older.dataset.pollId):null);""","""    const pendingCard=[...results.querySelectorAll('[data-poll-id]')].reverse().find(card=>{
      const entry=pollWrites.get(key(card.dataset.pollId));return entry&&entry.phase!=='sending';
    });
    load(null,null,pendingCard?pollReceiptUx370(pendingCard.dataset.pollId):null);""")
m=patch(m,'load(null,null,olderReceipt238(payload.p_poll))','load(null,null,pollReceiptUx370(payload.p_poll))')
dest.write_text(m);index.write_text(s)
print(digest(index),digest(dest))
