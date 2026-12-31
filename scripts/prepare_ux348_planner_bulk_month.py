"""Keep the coach's month-specific bulk editor from saving in a different view."""
from hashlib import sha256
from pathlib import Path
import sys
p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if sha256(raw).hexdigest()!='689ffa28e116817abc4b02b5700577fd3b694e40585ae1ef3942807dfea5bca6':
 raise ValueError('Unexpected UX347 baseline; review integration first')
x=raw.decode()
def one(a,b):
 global x
 if x.count(a)!=1:raise ValueError(('Unexpected anchor',a[:120],x.count(a)))
 x=x.replace(a,b,1)
one('<form id="plannerEditForm27" hidden>\n<fieldset', '''<form id="plannerEditForm27" hidden>
<div id="plannerEditScopeWarning348" hidden style="padding:10px;border:1px solid #d5a84a;background:#fff3d4;color:#60400a;border-radius:8px;font-size:1rem;line-height:1.45">
<p id="plannerEditScopeText348" role="status" style="margin:0"></p>
<button id="plannerEditReturn348" type="button" class="soft" style="font-size:0.9rem;min-height:44px;white-space:normal">編集中の月に戻る</button>
</div>
<fieldset''')
one('<button class="primary" type="submit">変更した下書きを保存</button>', '<button id="plannerEditSave348" class="primary" type="submit">変更した下書きを保存</button>')
one("let plannerMode26='month';","let plannerMode26='month';\nlet plannerEditMonthScope348='';\nlet plannerEditGeneration348=0;")
one("  $('plannerCopyMonth28').value=plannerIso26(nextMonth).slice(0,7);\n}", """  $('plannerCopyMonth28').value=plannerIso26(nextMonth).slice(0,7);
  syncPlannerEditScope348();
}""")
one('let plannerEdits27=[];\nfunction clearPlannerEdit27(){','''let plannerEdits27=[];
function plannerEditMatches348(){
 return !!plannerEditMonthScope348&&plannerMode26==='month'&&plannerIso26(plannerDate26).slice(0,7)===plannerEditMonthScope348;
}
function syncPlannerEditScope348(){
 const open=!$('plannerEditForm27').hidden;
 const mismatch=open&&!plannerEditMatches348();
 $('plannerEditScopeWarning348').hidden=!mismatch;
 $('plannerEditSave348').disabled=mismatch;
 $('plannerEditReturn348').disabled=$('plannerEditFields27').disabled;
 if(mismatch){
  const [year,month]=plannerEditMonthScope348.split('-');
  $('plannerEditScopeText348').textContent=year+'年'+Number(month)+'月の下書きを編集中です。入力内容は保持しています。保存する場合は編集中の月に戻ってください。';
 }
}
$('plannerEditReturn348').onclick=()=>{
 if(!token||$('athletes21').hidden||!plannerEditMonthScope348||$('plannerEditFields27').disabled)return;
 const date=plannerMonth28(plannerEditMonthScope348);if(!date)return;
 if($('planner26').dataset.singleDay99)$('plannerListToggle99').onclick();
 plannerMode26='month';
 for(const button of $('planner26').querySelectorAll('[data-view]'))button.setAttribute('aria-pressed',String(button.dataset.view==='month'));
 plannerGo28(date);
};
function clearPlannerEdit27(){
  plannerEditMonthScope348='';plannerEditGeneration348++;''')
one("  $('plannerEdit27').open=false;\n}", "  $('plannerEdit27').open=false;\n  syncPlannerEditScope348();\n}")
one("  $('plannerEditMonth27').textContent=$('plannerPeriod26').textContent+'の下書き';", """  plannerEditGeneration348++;
  plannerEditMonthScope348=plannerIso26(plannerDate26).slice(0,7);
  $('plannerEditMonth27').textContent=$('plannerPeriod26').textContent+'の下書き';""")
one("  $('plannerEditForm27').hidden=false;\n  $('plannerEditStatus27').textContent='';", "  $('plannerEditForm27').hidden=false;\n  $('plannerEditStatus27').textContent='';\n  syncPlannerEditScope348();")
one("  const status=$('plannerEditStatus27');\n  const changes=[];", """  const status=$('plannerEditStatus27');
  if(!plannerEditMatches348()){syncPlannerEditScope348();return;}
  const changes=[];""")
# An access-denied refresh can arrive while a bulk-save check is pending.
# Scope the continuation to this form instance, not just the same team.
start=x.index("$('plannerEditForm27').onsubmit=async event=>{")
end=x.index("\nlet bulkRows26=[];",start)
part=x[start:end]
if part.count('const context=menuContext24;')!=1 or part.count('if(context!==menuContext24)return;')!=3 or part.count('if(context===menuContext24){')!=1:
 raise ValueError('Unexpected bulk editor continuation anchors')
part=part.replace('const context=menuContext24;','const context=menuContext24,editGeneration=plannerEditGeneration348;')
part=part.replace('if(context!==menuContext24)return;','if(context!==menuContext24||editGeneration!==plannerEditGeneration348)return;')
part=part.replace('if(context===menuContext24){','if(context===menuContext24&&editGeneration===plannerEditGeneration348){')
part=part.replace('fields.disabled=true;','fields.disabled=true;syncPlannerEditScope348();')
part=part.replace('fields.disabled=false;','fields.disabled=false;syncPlannerEditScope348();')
x=x[:start]+part+x[end:]
# On confirmed access denial don't retain private edit rows; do not change request permissions.
one("if(error.isAccessError||error.isKnownAuthError)clearMenuList23();\n      button.hidden=false;", "if(error.isAccessError||error.isKnownAuthError){clearMenuList23();clearPlannerEdit27();}\n      button.hidden=false;")
p.write_text(x)
print(sha256(p.read_bytes()).hexdigest())
