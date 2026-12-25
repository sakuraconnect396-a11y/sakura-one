"""Beta172 -> show the selected child's invoice immediately, independent family read."""
from pathlib import Path
import hashlib,sys
dist=Path(sys.argv[1])/'dist';p=dist/'index.html';m=dist/'parent-fees-v1.mjs'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='f5ad05948aa51b0b74e96796424c52033805f4b9592800720a86c57d2f40c016'
assert hashlib.sha256(m.read_bytes()).hexdigest()=='84039305659feffffadbdab07704004f5a2b92df5aca8a211c4fdc31436d3c1a'
s=m.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a));s=s.replace(a,b)
replace("deadlineDate:due, status:statuses.get(row.payment_status)||'確認状況不明',","""deadlineDate:due,
   deadlineHint:unpaid&&validYen(amount)&&amount>0&&due?(due===today?'today':due<today?'past':''):'',
   status:statuses.get(row.payment_status)||'確認状況不明',""")
replace("function renderFamilyOverview(root,family){\n if(!family)return;\n const panel=el(root,'section',null,'fee-family-v1');panel.dataset.familyFeeV1='';","""function renderFamilyOverview(root,family,existing=null){
 if(!family)return;
 const panel=existing||el(root,'section',null,'fee-family-v1');panel.dataset.familyFeeV1='';
 if(existing)panel.replaceChildren();""")
replace("el(panel,'h3','ご家族の今月の月謝（同じチーム）');\n if(family.kind==='error')","""el(panel,'h3','ご家族の今月の月謝（同じチーム）');
 if(family.kind==='loading'){el(panel,'p','家族の月謝を確認中…','fee-guide-v1').setAttribute('role','status');return;}
 if(family.kind==='error')""")
replace("export function renderParentFeeStatus(root,state,{refresh,restoreFocus=false,expandedGroups=[]}={}) {","""// Finish only the family panel for the current view; leave the individual
// statement, keyboard focus and opened history groups intact.
export function updateParentFamilyOverview173(root,family){
 const panel=root.querySelector('[data-family-fee-v1]');
 if(panel)renderFamilyOverview(root,family,panel);
}
export function renderParentFeeStatus(root,state,{refresh,restoreFocus=false,expandedGroups=[]}={}) {""")
replace(" renderFamilyOverview(root,state.family);\n if(!state.rows.length)return;",""" if(!state.rows.length){renderFamilyOverview(root,state.family);return;}""")
replace("else due.textContent=fee.deadline;\n  if(fee.tone==='waiting'){","""else due.textContent=fee.deadline;
  if(fee.deadlineHint){
   const hint=el(due,'small',fee.deadlineHint==='today'?'期限は今日です':'期限を過ぎています（コーチ確認待ち）','feeDeadline173');
   hint.dataset.timing=fee.deadlineHint;
  }
  if(fee.tone==='waiting'){""")
replace("else el(root,'p','今月分の月謝はまだ表示されていません。');\n if(waiting.length){","""else el(root,'p','今月分の月謝はまだ表示されていません。');
 renderFamilyOverview(root,state.family);
 if(waiting.length){""")
new=dist/'parent-fees-173.mjs';assert not new.exists();new.write_text(s)
s=p.read_text()
replace("import('./parent-fees-v1.mjs')","import('./parent-fees-173.mjs')")
replace("""const rows=await fees.readParentFees(request,{team,athleteId:athlete.id,active});
   const familyResult=await familyRead;if(!active())return;
   let family=null;""","""const rows=await fees.readParentFees(request,{team,athleteId:athlete.id,active});
   if(!active())return;
   const hasFamily=children.length>1;
   render(root,{kind:'ready',rows,today,family:hasFamily?{kind:'loading'}:null},{refresh:load,restoreFocus:document.activeElement===status,expandedGroups});
   const familyResult=await familyRead;if(!active()||!hasFamily)return;
   let family=null;""")
replace("if(active())render(root,{kind:'ready',rows,today,family},{refresh:load,restoreFocus:document.activeElement===status,expandedGroups});","if(active())fees.updateParentFamilyOverview173(root,family);")
replace('</head>','''<style id="parentFeePriority173">
#cloud20 .feeDeadline173{display:block;margin-top:4px;padding:3px 6px;border-radius:7px;line-height:1.4;font-size:.78rem;font-weight:700;color:#865408;background:#fff0d6}
#cloud20 .feeDeadline173[data-timing=past]{color:#8d2852;background:#f9dee9}
#cloud20 .parent-fees-v1 .fee-card-v1+.fee-family-v1{margin-top:12px}
</style></head>''')
replace('更新172','更新173');p.write_text(s)
print('index',hashlib.sha256(p.read_bytes()).hexdigest(),'js',hashlib.sha256(new.read_bytes()).hexdigest())
