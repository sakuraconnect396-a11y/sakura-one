"""Exact beta277: seed the coach's new draft from the selected date; preserve draft/manual date."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='db0534689e0d7fc3c49f60c677634e0d6cb0269055272a3577822cdb31df6674'
x=p.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a[:100],x.count(a))
 x=x.replace(a,b)
rep('<label>練習日<input id="menuDate24" type="date" required></label>', '<label>練習日<input id="menuDate24" type="date" required aria-describedby="menuDateHint278"></label><p id="menuDateHint278" class="muted" role="status" hidden></p>')
rep("let editingMenu24=null;", "let editingMenu24=null,menuDateManual278=false;")
rep("function resetMenuForm24(){\n  editingMenu24=null;", """function seedMenuDate278(day=plannerIso26(plannerDate26)){
  if($('menuFields24').disabled)return;
  const date=$('menuDate24'),hint=$('menuDateHint278');
  const dirty=editingMenu24!==null||menuDateManual278||['menuKind29','menuDetail24','menuNotes24','customMenuKind37'].some(id=>$(id).value!=='');
  if(!dirty)date.value=day;
  hint.hidden=!dirty||date.value===day;
  hint.textContent=hint.hidden?'':'入力中の下書きの日付は変更していません。保存前に練習日を確認してください。';
}
$('menuDate24').addEventListener('input',()=>{menuDateManual278=true;seedMenuDate278();});
$('plannerEditor26').addEventListener('toggle',()=>{if($('plannerEditor26').open)seedMenuDate278();});
function resetMenuForm24(){
  editingMenu24=null;menuDateManual278=false;
  $('menuDateHint278').hidden=true;$('menuDateHint278').textContent='';""")
rep("$('menuCancel24').onclick=resetMenuForm24;", "$('menuCancel24').onclick=()=>{resetMenuForm24();seedMenuDate278();};")
rep("  editingMenu24=copy?null:row.id;\n  $('menuFormTitle24')", "  editingMenu24=copy?null:row.id;menuDateManual278=true;\n  $('menuFormTitle24')")
rep("  $('menuDate24').value=row.training_date;","  $('menuDate24').value=row.training_date;seedMenuDate278();")
rep(" planner.dataset.singleDay99=date;"," planner.dataset.singleDay99=date;seedMenuDate278(date);")
rep("  $('plannerPeriod26').textContent=plannerMode26", "  seedMenuDate278(plannerIso26(plannerDate26));\n  $('plannerPeriod26').textContent=plannerMode26")
rep("    if(context===menuContext24)fields.disabled=false;\n  }\n};\nfunction clearMenus23(){","    if(context===menuContext24){fields.disabled=false;seedMenuDate278();}\n  }\n};\nfunction clearMenus23(){")
rep('更新277','更新278')
p.write_text(x)
