"""Exact beta285: show already-read team practice notes in expanded Home cards."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='9bb39328d57d813d2414402cad25d1a4fa8791d50bd2c94b0824282bacfae9a4'
x=p.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a[:100],x.count(a))
 x=x.replace(a,b)
rep("name.textContent=category.detail.split('\\n')[0];summary.append(date,name);const detail=document.createElement('p');detail.style.whiteSpace='pre-wrap';detail.textContent=(kind?menuKindLabels29.get(kind)+'\\n':'')+category.detail+(row.notes?'\\n'+row.notes:'');item.append(summary,detail);target.append(item);}", """name.textContent=category.detail.split('\\n')[0];summary.append(date,name);
 const detail=document.createElement('p');detail.style.whiteSpace='pre-wrap';detail.style.overflowWrap='anywhere';
 detail.textContent=(kind?menuKindLabels29.get(kind)+'\\n':'')+category.detail+(row.notes?'\\n'+row.notes:'');
 item.append(summary,detail);
 // practiceDays47 already fetched the scoped event notes. Decode with the
 // existing schedule parser; don't expose serialization markers or fetch any
 // additional data. Diary and published menu notes keep their existing path.
 const practiceNote286=row.event?eventParts47('practice',row.event.notes).notes:'';
 if(practiceNote286){const note=scheduleElement037('p','備考：'+practiceNote286);note.style.whiteSpace='pre-wrap';note.style.overflowWrap='anywhere';item.append(note);}
 target.append(item);}""")
rep('更新285','更新286')
p.write_text(x)
