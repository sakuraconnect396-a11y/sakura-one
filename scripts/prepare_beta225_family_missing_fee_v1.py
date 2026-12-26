"""Beta224 parent family summary: identify missing linked children's unshown monthly statement."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1])
index=root/'index.html';src=root/'parent-fees-173.mjs'
assert hashlib.sha256(index.read_bytes()).hexdigest()=='7c01b38f62250259a7da011b51203ac723934b38fde27cd95ba285cd9c8fd701'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='c701b4e620659737af280ea1bae3e487cb9a567ac65a88eff4aeec2ac2b6e547'
s=src.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
rep("return {month:labelMonth(month),rows:summary,missing:children.length-seen.size,complete,",
"""// Include only the already displayed, linked roster. A missing RLS-visible
 // invoice is not evidence that it was never issued or that nothing is owed.
 // Never infer a figure, payment status, course or due date from the roster.
 const byChild225=new Map(rows.map((row,i)=>[row.athlete_id,summary[i]]));
 const displayRows225=children.map(child=>byChild225.get(child.id)||{name:child.name,missing:true});
 return {month:labelMonth(month),rows:displayRows225,missing:children.length-seen.size,complete,""")
rep("const name=el(row,'strong',child.name);name.className='fee-family-name-v1';",
"""const name=el(row,'strong',child.name);name.className='fee-family-name-v1';
  if(child.missing){
   row.dataset.feeMissing225='';
   el(row,'p','今月分の月謝はまだ表示されていません。','fee-guide-v1');
   continue;
  }""")
rep("'表示できる月謝はありません。月謝が見つからないときはコーチにご確認ください。'",
    "'このお子さんの表示できる月謝はありません。月謝が見つからないときはコーチにご確認ください。'")
(root/'parent-fees-225.mjs').write_text(s)
i=index.read_text()
for a,b in [("import('./parent-fees-173.mjs')","import('./parent-fees-225.mjs')"),('更新224）','更新225）')]:
 assert i.count(a)==1,a
 i=i.replace(a,b)
index.write_text(i)
