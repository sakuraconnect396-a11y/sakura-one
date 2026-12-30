"""Reject an inconsistent training-menu page before duplicate copy/edit rows render."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
if hashlib.sha256(p.read_bytes()).hexdigest()!='a3ab801ba8449733bdd03415a9573f6685c8cb2c038fdd143d8cd618e33c05a7':
 raise ValueError('Unexpected base; review current source before integration')
x=p.read_text()
def replace(a,b):
 global x
 if x.count(a)!=1:raise ValueError(('Unexpected anchor',a[:80]))
 x=x.replace(a,b)
replace("""    if(generation!==menuGeneration23)return;
    plannerPracticesLoaded289=Array.isArray(practices);""","""    if(generation!==menuGeneration23)return;
    // Offset pages can overlap if another coach adds/removes a menu.
    // Do not silently deduplicate: a missing row may also be present.
    const seen331=new Set(plannerRows26.map(row=>row.id));
    const valid331=Array.isArray(rows)&&rows.length<=menuPageSize25+1&&rows.every(row=>{
      if(typeof row?.id!=='string'||!row.id.trim()||seen331.has(row.id))return false;
      seen331.add(row.id);return true;
    });
    if(!valid331){
      clearMenuList23(); // also invalidates detached row edit/copy controls
      notifyCalendar98('rows');
      button.hidden=false;
      status.textContent='練習メニューの一覧に重複または不整合があります。コピー・一括編集の前に一覧を更新してください。';
      return;
    }
    plannerPracticesLoaded289=Array.isArray(practices);""")
p.write_text(x)
print(hashlib.sha256(p.read_bytes()).hexdigest())
