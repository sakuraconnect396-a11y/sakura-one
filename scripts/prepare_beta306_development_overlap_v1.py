"""Reject detected duplicate diary/competition IDs before calculating development reports."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='13c95d9c5d5cb4a3ed43f89e1619a78bf9d893be20bb53e1a4f015677b148803'
h=p.read_text()
a="""  if(!current())return;
  if(summary)renderBest92(summary,allRecords);
  const records=developmentRecords038(allRecords),reviews=new Map(verified.map(v=>[v.standard_id,v.id]));"""
b="""  if(!current())return;
  // Offset pagination can overlap after an intervening write. Reject detected
  // inconsistent identities before rendering PB, goals or summed diary distance.
  // Separate sessions on the same day remain distinct by their record IDs.
  for(const rows of [allRecords,logs]){
   const ids=new Set();
   for(const row of rows){
    if(typeof row?.id!=='string'||!row.id||ids.has(row.id))throw Error('Inconsistent development records');
    ids.add(row.id);
   }
  }
  if(summary)renderBest92(summary,allRecords);
  const records=developmentRecords038(allRecords),reviews=new Map(verified.map(v=>[v.standard_id,v.id]));"""
assert h.count(a)==1 and h.count('更新305')==1
p.write_text(h.replace(a,b).replace('更新305','更新306'))
