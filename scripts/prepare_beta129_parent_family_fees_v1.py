"""Beta128 -> beta129: parent-only current-family invoice overview."""
from pathlib import Path
import hashlib,sys,shutil
dist=Path(sys.argv[1])/'dist';root=Path(__file__).resolve().parents[1]
index=dist/'index.html';sw=dist/'sw.js';module=dist/'parent-fees-v1.mjs'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(index)=='f725c03dc834a57c868dad97e42b131719523d81ef02160c7f3823c933a9df23'
assert digest(sw)=='b6bcffaf677a6a5df06eaca5bd938e7a9e1702425cf5f01e5c262c4a473b3d67'
assert digest(module)=='31d0dd123d9ef445f0b51af64af86707d051eb9a0ee42051e2d591327a19e05c'
s=index.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
replace('.fee-history-v1{margin-top:10px}', '''.fee-family-v1{background:#fff5f9;border:1px solid #ecc8d8;border-radius:12px;margin:12px 0;padding:12px;min-width:0;overflow-wrap:anywhere}
.fee-family-v1 h3{margin:0 0 5px;color:#8d1649;font-size:1rem}
.fee-family-totals-v1{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:6px;margin:8px 0;align-items:start}
.fee-family-totals-v1 dt{font-size:.85rem;min-width:0;line-height:1.4}
.fee-family-totals-v1 dd{margin:0;text-align:right;font-weight:750;font-variant-numeric:tabular-nums}
.fee-family-totals-v1 dt:first-child,.fee-family-totals-v1 dd:nth-child(2){font-weight:800;color:#8d1649}
.fee-family-child-v1{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:5px;padding:9px;margin:6px 0;background:#fff;border:1px solid #efd8e3;border-radius:10px;align-items:center}
.fee-family-name-v1,.fee-family-child-v1>p{grid-column:1/-1;overflow-wrap:anywhere;margin:0}
.fee-family-amount-v1{font-weight:750;overflow-wrap:anywhere}
.fee-family-child-v1 .fee-state-v1{font-size:.72rem;max-width:125px;line-height:1.35;overflow-wrap:anywhere;text-align:center}
.fee-history-v1{margin-top:10px}''')
replace('const fee=appendParentFees035(content,team,athlete,session);','const fee=appendParentFees035(content,team,athlete,session,athletes.map(a=>({id:a.id,name:a.name})));')
replace('function appendParentFees035(panel,team,athlete,session){','function appendParentFees035(panel,team,athlete,session,children=[]){')
replace("  $('manage45').dataset.cloudTab==='records'&&teamSettings039.get(team)?.show_fees!==false;","  $('manage45').dataset.cloudTab==='records'&&teamSettings039.get(team)?.show_fees!==false&&\n  teamNotesMembership052.some(m=>m.role==='parent'&&m.teams?.id===team);")
replace("   const rows=await fees.readParentFees(request,{team,athleteId:athlete.id,active});\n   if(active())render(root,{kind:'ready',rows,today:trainingToday039()},{refresh:load,restoreFocus:document.activeElement===status,expandedGroups});",'''   const today=trainingToday039();
   // Both reads remain authorized, scoped, and independent. A failed family
   // overview never removes an otherwise valid individual fee statement.
   const familyRead=children.length>1?fees.readFamilyFees(request,{team,children,today,active}).then(rows=>({kind:'ready',rows})).catch(()=>({kind:'error'})):Promise.resolve(null);
   const rows=await fees.readParentFees(request,{team,athleteId:athlete.id,active});
   const familyResult=await familyRead;if(!active())return;
   let family=null;
   if(familyResult){
    try{if(familyResult.kind!=='ready')throw Error('Family unavailable');family={kind:'ready',value:fees.classifyFamilyFees(familyResult.rows,{team,children,today,selectedId:athlete.id,selectedRows:rows})};}
    catch{family={kind:'error'};}
   }
   if(active())render(root,{kind:'ready',rows,today,family},{refresh:load,restoreFocus:document.activeElement===status,expandedGroups});''')
replace('β版 0.52（更新128）','β版 0.52（更新129）')
index.write_text(s);w=sw.read_text();assert w.count('ui128')==1;sw.write_text(w.replace('ui128','ui129'));shutil.copyfile(root/'parent-fees-v1.mjs',module)
print('candidate',digest(index),digest(sw),digest(module))
