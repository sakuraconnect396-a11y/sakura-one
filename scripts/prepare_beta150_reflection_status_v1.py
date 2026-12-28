"""Exact beta149 presentation update, keep authorized reflection status RPC."""
from pathlib import Path
import sys,hashlib
p=Path(sys.argv[1])/'index.html';m=p.with_name('reflection-app-052.mjs')
assert hashlib.sha256(p.read_bytes()).hexdigest()=='e32f8903494f1690373585607ecb650da8e5a0fd920390b323af540a366c774a'
assert hashlib.sha256(m.read_bytes()).hexdigest()=='57bfd4032d7af02fd25f85333637a8cb90e782ea084f0de653d7249be627bfd7'
s=m.read_text();a=s.index('function renderCoachStatus(');b=s.index('\nexport async function mountCoachAssignments',a);block=s[a:b]
def rep(old,new):
 global block
 assert block.count(old)==1,(old[:100],block.count(old))
 block=block.replace(old,new)
rep(" const names=new Map(rows.map(row=>[row.id,row.name]));let generation=0, results=[];", """ const names=new Map(rows.map(row=>[row.id,row.name]));let generation=0,results=[],loaded=false;
 const summary=el(doc,'div'),progress=el(doc,'progress'),total=el(doc,'strong'),rate=el(doc,'span'),count=note(doc),search=el(doc,'input');
 summary.className='reflection-status-summary150';summary.hidden=true;progress.setAttribute('aria-label','担当選手の提出率');
 search.type='search';search.maxLength=80;search.placeholder='氏名の一部';search.disabled=true;
 summary.append(total,rate,progress,el(doc,'p','集計対象は、この期間・予定の担当選手のみです。対象外の選手は未提出に含めません。'));
 const searchLabel=labelled(doc,'提出状況の氏名検索',search);searchLabel.hidden=true;
 msg.after(summary,searchLabel,count);body.className='reflection-status-list150';
 const normalize=value=>String(value).normalize('NFKC').toLocaleLowerCase('ja').replace(/\\s+/g,'');
 function clearResults(){loaded=false;results=[];search.value='';search.disabled=true;searchLabel.hidden=true;summary.hidden=true;count.textContent='';body.replaceChildren();filter.disabled=true;}
""")
rep("""  body.replaceChildren();
  for(const row of results){
   if(!names.has(row.athlete_id)||filter.value==='missing'&&row.submitted||filter.value==='submitted'&&!row.submitted)continue;
   body.append(el(doc,'p',names.get(row.athlete_id)+'：'+(row.submitted?'提出済み':'未提出')));
  }
 }
 filter.onchange=render;""","""  if(!mounted()||!loaded)return;
  body.replaceChildren();
  const query=normalize(search.value),filtered=results.filter(row=>
    names.has(row.athlete_id)&&!(filter.value==='missing'&&row.submitted)&&!(filter.value==='submitted'&&!row.submitted)&&(!query||normalize(names.get(row.athlete_id)).includes(query)));
  count.textContent=filtered.length+'名を表示 ／ 対象 '+results.length+'名';
  if(!filtered.length&&results.length)body.append(el(doc,'p','条件に合う担当選手はいません。'));
  for(const row of filtered){
   const card=el(doc,'p',names.get(row.athlete_id)+'：'+(row.submitted?'提出済み':'未提出'));
   card.className='reflection-status-card150';card.dataset.submissionStatus=row.submitted?'submitted':'missing';body.append(card);
  }
 }
 filter.onchange=search.oninput=render;""")
rep("const g=++generation,p=period.value;keyRoot.replaceChildren();deadline.replaceChildren();body.replaceChildren();msg.textContent='';results=[];", "const g=++generation,p=period.value;keyRoot.replaceChildren();deadline.replaceChildren();clearResults();msg.textContent='';filter.value='all';")
rep("   results=[];render();msg.textContent='取得中…';", "   clearResults();msg.textContent='取得中…';")
rep("""    results=response.filter(x=>names.has(x.athlete_id)).sort((a,b)=>names.get(a.athlete_id).localeCompare(names.get(b.athlete_id),'ja'));
    const submitted=results.filter(x=>x.submitted).length;
    msg.textContent=results.length?'提出済み '+submitted+'名 ／ 未提出 '+(results.length-submitted)+'名':'対象の担当選手はいません。';render();""", """    if(response.some(x=>typeof x.submitted!=='boolean'))throw Error('Invalid submission state');
    results=response.filter(x=>names.has(x.athlete_id)).sort((a,b)=>names.get(a.athlete_id).localeCompare(names.get(b.athlete_id),'ja'));
    const submitted=results.filter(x=>x.submitted).length;
    msg.textContent=results.length?'提出済み '+submitted+'名 ／ 未提出 '+(results.length-submitted)+'名':'対象の担当選手はいません。';
    if(!results.length)return;
    total.textContent='集計対象 '+results.length+'名';rate.textContent='提出率 '+Math.round(submitted/results.length*100)+'%';
    progress.max=results.length;progress.value=submitted;summary.hidden=false;
    loaded=true;filter.disabled=false;search.disabled=false;searchLabel.hidden=false;render();""")
rep("  key.onchange=()=>{loadSeq++;results=[];render();msg.textContent='';loadDeadline();};","  key.onchange=()=>{loadSeq++;clearResults();filter.value='all';msg.textContent='';loadDeadline();};")
rep("  filter.disabled=false;\n  loadDeadline();","  loadDeadline();")
s=s[:a]+block+s[b:];m.write_text(s)
html=p.read_text();assert html.count('更新149）')==1;html=html.replace('更新149）','更新150）')
css='''#cloud20 .reflection-status-summary150:not([hidden]){display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;background:#fff2f7;border:1px solid #e1c9d5;border-radius:12px;padding:12px;margin:8px 0}
#cloud20 .reflection-status-summary150 progress{width:100%;height:18px;accent-color:#a63064}
#cloud20 .reflection-status-summary150 p{font-size:.84em;margin:0;flex-basis:100%;overflow-wrap:anywhere}
#cloud20 .reflection-status-card150{border:1px solid #e1c9d5;border-left:4px solid #b76228;border-radius:9px;padding:10px;margin:6px 0;background:white;overflow-wrap:anywhere;font-weight:600}
#cloud20 .reflection-status-card150[data-submission-status="submitted"]{border-left-color:#32745e}
'''
p.write_text(html.replace('</style>',css+'</style>',1))
print('index',hashlib.sha256(p.read_bytes()).hexdigest(),'module',hashlib.sha256(m.read_bytes()).hexdigest())
