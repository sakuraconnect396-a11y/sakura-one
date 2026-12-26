"""Exact beta144, common self-best summary and local history filters."""
from pathlib import Path
import hashlib,sys
dist=Path(sys.argv[1])/'dist'
for f,d in {'index.html':'7b0fcb1f85435d19ecb6d59a0c0b833e1f4ee1b3c4af998056a9dcad2d84bbf2','sw.js':'47e897aa6075d1b0065a2d91d04fce280911f4db6e8a7eed88efd3fc2615b579'}.items():
 assert hashlib.sha256((dist/f).read_bytes()).hexdigest()==d,f
p=dist/'index.html';s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
replace("function appendMemberCompetition66(panel,team,athlete,role,session){const section=document.createElement('details'),summary=document.createElement('summary'),entry=document.createElement('div'),history=document.createElement('div');summary.textContent=athlete.name+'の競技記録';section.append(summary,entry,history);panel.append(section);","function appendMemberCompetition66(panel,team,athlete,role,session){const section=document.createElement('details'),summary=document.createElement('summary'),entry=document.createElement('div'),history=document.createElement('div'),best=document.createElement('div');summary.textContent=athlete.name+'の競技記録';section.append(summary,best,entry,history);panel.append(section);")
replace("if(role==='parent'){\n   const clear=()=>{\n     generation++;\n     section.open=false;\n     history.replaceChildren();\n   };","if(role==='parent'){\n   const clear=()=>{\n     generation++;\n     section.open=false;\n     best.replaceChildren();history.replaceChildren();\n   };")
replace("history.textContent='取得中…';\n  try{\n   const showNotes=role==='athlete'","best.replaceChildren();history.textContent='取得中…';\n  try{\n   const showNotes=role==='athlete'")
replace("history.replaceChildren();\n   if(!rows.length){history.textContent='競技記録はありません。';return;}\n   appendCompetitionGrowth67(history,rows);","history.replaceChildren();\n   appendPBOverview145(best,rows);\n   if(!rows.length){history.textContent='競技記録はありません。';return;}\n   appendCompetitionGrowth67(history,rows);")
start=s.index('function appendCompetitionList56(');end=s.index('async function loadCompetitionSelection56(',start)
s=s[:start]+'''function appendPBOverview145(root,rows){
 root.replaceChildren();const heading=scheduleElement037('h4','種目別 自己ベスト候補');root.append(heading);
 const groups=competitionGrowth67(rows);
 if(!groups.length){root.append(scheduleElement037('p','公式・承認済みの自己ベスト候補はありません。'));return;}
 const grid=document.createElement('div');grid.className='pb145-grid';
 for(const g of groups){
  const card=document.createElement('div'),point=g.points.find(p=>p.value===g.best);
  card.className='pb145-card';card.append(scheduleElement037('small',g.event+'（'+({seconds:'タイム',meters:'距離・高さ',points:'得点'}[g.unit])+'）'),scheduleElement037('strong',formatResult56(g.best,g.unit)));
  if(point)card.append(scheduleElement037('small',competitionRecordDateV1(point.date)||point.date));
  grid.append(card);
 }
 root.append(grid,scheduleElement037('p','閲覧できる公式・承認済み記録から集計した候補です。公認条件の完全判定は未対応です。'));
}
function appendCompetitionList56(root,rows,current,render,initialCount=50){
 if(!rows.length)return ()=>0;
 const heading=scheduleElement037('h4','競技記録の一覧'),controls=document.createElement('div'),list=document.createElement('div'),status=document.createElement('p'),more=document.createElement('button');
 controls.className='competition145-filters';status.setAttribute('role','status');
 const event=scheduleSelect037('記録の種目',[['','すべての種目'],...[...new Set(rows.map(r=>r.event||''))].filter(Boolean).sort((a,b)=>a.localeCompare(b,'ja')).map(v=>[v,v])]);
 const labels=[['','すべて'],['pending','承認待ち'],['approved','承認済'],['rejected','差し戻し']];
 const approval=scheduleSelect037('承認状況で絞り込む',labels.map(([v,label])=>[v,label+'（'+(v?rows.filter(r=>r.approval_status===v).length:rows.length)+'件）']));
 controls.append(event.wrap,approval.wrap);more.type='button';more.textContent='さらに50件を表示';
 root.append(heading,controls,status,list,more);
 const nodes=new Map();let shown=0,maxShown=0,matching=[];
 function update(reset){
  if(!current())return;
  matching=rows.map((r,i)=>({r,i})).filter(({r})=>(!event.select.value||r.event===event.select.value)&&(!approval.select.value||r.approval_status===approval.select.value));
  if(reset)shown=0;
  const end=Math.min(shown+(reset?50:initialCount),matching.length);
  // Keep existing cards mounted, including in-flight coach decisions, when filtering.
  // Only present the current matching subset; never issue a new request on a filter change.
  const visible=new Set(matching.slice(0,end).map(x=>x.i));
  for(const [i,node] of nodes)node.hidden=!visible.has(i);
  for(const {r,i} of matching.slice(0,end)){
   if(!nodes.has(i)){
    const node=render(r);nodes.set(i,node);
    const next=[...nodes.keys()].filter(k=>k>i).sort((a,b)=>a-b)[0];
    list.insertBefore(node,next===undefined?null:nodes.get(next));
   }
   maxShown=Math.max(maxShown,i+1);
  }
  shown=end;
  status.textContent=matching.length?'全'+matching.length.toLocaleString('ja-JP')+'件のうち'+shown.toLocaleString('ja-JP')+'件を表示'+(matching.length!==rows.length?'（全記録 '+rows.length+'件）':''):'条件に合う競技記録はありません。';
  more.hidden=shown===matching.length;
 }
 event.select.onchange=approval.select.onchange=()=>update(true);
 more.onclick=()=>{initialCount=50;update(false);};
 update(false);return ()=>maxShown;
}
'''+s[end:]
start=s.index('  const best=new Map();for(const row of rows){',s.index('async function loadCompetitionSelection56'))
end=s.index("  if(!rows.length)root.append('競技記録はありません。');",start)
s=s[:start]+"  appendPBOverview145(pb,rows);\n"+s[end:]
replace("heading.textContent='自己ベスト候補・成長推移';","heading.textContent='種目別の成長推移';")
replace('更新144','更新145')
replace('</head>','''<style>
.pb145-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;min-width:0}
.pb145-card{display:grid;gap:5px;background:#fff1f6;border:1px solid #ecd5e1;border-radius:12px;padding:10px;min-width:0;overflow-wrap:anywhere}
.pb145-card strong{color:#a40b4a;font-size:1.18rem;font-variant-numeric:tabular-nums;line-height:1.25}
.pb145-card small{font-size:.82rem;color:#684d5b;line-height:1.4}
.competition145-filters{display:grid;gap:6px;grid-template-columns:minmax(0,1fr);margin:8px 0}
.competition145-filters select{min-height:44px;max-width:100%}
#competitionPB56{display:block;min-width:0}
@media(max-width:350px){.pb145-grid{grid-template-columns:1fr}}
</style></head>''')
p.write_text(s)
