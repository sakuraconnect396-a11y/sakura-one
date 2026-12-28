"""Exact beta147 presentation: reflection history filters across authorized index."""
from pathlib import Path
import sys,hashlib
p=Path(sys.argv[1])/'index.html'
m=p.with_name('reflection-app-052.mjs')
assert hashlib.sha256(p.read_bytes()).hexdigest()=='b20aa815b533f7b9f55395d8eb8d5391c041313452143346ad179b5b9a3d00ca'
assert hashlib.sha256(m.read_bytes()).hexdigest()=='b5aab34f19f9511fcecbac7863f2f6a706d19ef6fb9b92d63dca652c234bf0e2'
s=m.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
rep("  const entries=el(doc,'div'),count=el(doc,'p');root.append(count,entries);\n  let shown=0;","""  const entries=el(doc,'div'),count=note(doc),controls=el(doc,'div');
  controls.className='reflection-history-filters148';
  const type=el(doc,'select'),status=el(doc,'select');
  type.append(option(doc,'all','すべての種類'),...periods.map(p=>option(doc,p,label[p])));
  status.append(option(doc,'all','すべて'),option(doc,'submitted','提出済み'),option(doc,'memo','保存済みメモ'));
  controls.append(labelled(doc,'履歴の種類',type));
  if(!parent)controls.append(labelled(doc,'履歴の状態',status));
  if(rows.length)root.append(controls);
  root.append(count,entries);
  let shown=0,filtered=rows,lastType='all',lastStatus='all',filterGeneration=0;
  function applyFilter(){
   if(!viewingHistory())return;
   if([...entries.querySelectorAll('textarea')].some(input=>input.value.trim())&&!doc.defaultView.confirm('入力中のコメントを閉じて、履歴の表示を切り替えますか？')){
    type.value=lastType;status.value=lastStatus;return;
   }
   lastType=type.value;lastStatus=status.value;
   filtered=rows.filter(row=>(lastType==='all'||row.period===lastType)&&(parent||lastStatus==='all'||row.status===lastStatus));
   filterGeneration++;shown=0;entries.replaceChildren();eventLabels.clear();appendPage();
  }
  type.onchange=status.onchange=applyFilter;""")
rep("  const page=rows.slice(shown,shown+(parent?rows.length:30)), first=entries.childElementCount;","""  const filterVersion=filterGeneration;
  const page=filtered.slice(shown,shown+(parent?filtered.length:30)), first=entries.childElementCount;""")
rep("   const entry=el(doc,'details'),title=el(doc,'summary',parentHistoryTitle(row)),body=el(doc,'div');","""   const entry=el(doc,'details'),title=el(doc,'summary',parentHistoryTitle(row)),body=el(doc,'div');
   entry.className='reflection-history-card148';entry.dataset.historyId=row.id;entry.dataset.historyPeriod=row.period;""")
rep("    const g=++opened, entryCurrent=()=>viewingHistory()&&entry.open&&g===opened;","    const g=++opened, entryCurrent=()=>viewingHistory()&&filterVersion===filterGeneration&&entries.contains(entry)&&entry.open&&g===opened;")
rep("""  shown+=page.length;count.textContent=parent?'':shown+'件／'+rows.length+'件を表示';
  more.remove();if(shown<rows.length)root.append(more);""","""  shown+=page.length;
  const narrowed=lastType!=='all'||lastStatus!=='all';
  count.textContent=!filtered.length&&rows.length?'条件に合う振り返りはありません。'
   :parent&&!narrowed?'':shown+'件／'+filtered.length+'件を表示'+(narrowed?'（全'+rows.length+'件）':'');
  more.remove();if(shown<filtered.length)root.append(more);""")
rep("if(eventLabels.size)void historyEvents(ctx,[...eventLabels.keys()],viewingHistory,event=>{","if(eventLabels.size)void historyEvents(ctx,[...eventLabels.keys()],()=>viewingHistory()&&filterVersion===filterGeneration,event=>{")
m.write_text(s)
html=p.read_text();assert html.count('更新147）')==1
html=html.replace('更新147）','更新148）')
css='''#cloud20 .reflection-history-filters148{display:grid;grid-template-columns:minmax(0,1fr);gap:8px;margin:10px 0}
#cloud20 .reflection-history-filters148 select{max-width:100%;width:100%;min-height:44px}
#cloud20 .reflection-history-card148{border:1px solid #e1c9d5;border-radius:10px;padding:2px 8px;margin:8px 0;overflow-wrap:anywhere;background:#fff}
#cloud20 .reflection-history-card148>summary{font-weight:700;color:#80234d}
'''
p.write_text(html.replace('</style>',css+'</style>',1))
print('index',hashlib.sha256(p.read_bytes()).hexdigest(),'module',hashlib.sha256(m.read_bytes()).hexdigest())
