"""Distinguish same-day injury-related diary choices using existing session labels."""
from pathlib import Path
from hashlib import sha256
import sys

p=Path(sys.argv[1])/'index.html'
if sha256(p.read_bytes()).hexdigest()!='7d69b01e0bb64e0bf44f8af9564efcda52d5bd44ff63887617f83ffabe7d0e69':
    raise ValueError('Unexpected UX391 baseline; review integration first')
s=p.read_text()
def replace(old,new):
    global s
    if s.count(old)!=1:
        raise ValueError('Unexpected injury diary anchor')
    s=s.replace(old,new,1)
replace("  const diaries=new Map(logs.map(l=>[l.id,l.log_date]));",
"""  // The fetched log_date,id order is the same as the diary calendar.
  // Number sessions across all authorized logs before limiting the picker.
  const injuryDiaryTotalsUx392=new Map(),injuryDiarySeenUx392=new Map();
  for(const log of logs)injuryDiaryTotalsUx392.set(log.log_date,(injuryDiaryTotalsUx392.get(log.log_date)||0)+1);
  const diaries=new Map(logs.map(log=>{
   const index=injuryDiarySeenUx392.get(log.log_date)||0;
   injuryDiarySeenUx392.set(log.log_date,index+1);
   return [log.id,log.log_date+' ／ '+sessionTitle93(log,index,injuryDiaryTotalsUx392.get(log.log_date))];
  }));""")
replace("...logs.slice(-30).reverse().map(l=>[l.id,l.log_date])",
        "...logs.slice(-30).reverse().map(l=>[l.id,diaries.get(l.id)])")
p.write_text(s)
print(sha256(p.read_bytes()).hexdigest())
