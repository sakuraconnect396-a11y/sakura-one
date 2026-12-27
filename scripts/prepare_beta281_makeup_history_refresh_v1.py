"""Exact beta280: keep makeup refresh at the history heading; small initial page."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='d171cc1bd5d9683c11af2349a6c450d9dbfb6bcaaa9ddcc91462362bbf5b4fd7'
x=p.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a[:100],x.count(a))
 x=x.replace(a,b)
rep("let generation=0, requestedSource='',requestedTarget='',historyFilter135='all';","let generation=0, requestedSource='',requestedTarget='',historyFilter135='all',historyLimit281=10;")
rep("const appendHistory=()=>{const end=Math.min(shown+50,filteredHistory.length);for(;shown<end;shown++)historyList.append(makeupHistoryCard82(filteredHistory[shown],eventsById,label));more.hidden=shown>=filteredHistory.length;};","""const appendHistory=()=>{const end=Math.min(historyLimit281,filteredHistory.length);for(;shown<end;shown++)historyList.append(makeupHistoryCard82(filteredHistory[shown],eventsById,label));more.hidden=shown>=filteredHistory.length;
  historyCount.textContent=filteredHistory.length?shown+' / '+filteredHistory.length+'件を表示':'この状況の申請はありません。';
 };""")
rep("function filterHistory(value){historyFilter135=value;filteredHistory=value==='all'?history:history.filter(h=>h.status===value);shown=0;historyList.replaceChildren();","function filterHistory(value){if(value!==historyFilter135)historyLimit281=10;historyFilter135=value;filteredHistory=value==='all'?history:history.filter(h=>h.status===value);shown=0;historyList.replaceChildren();")
rep("historyCount.textContent=filteredHistory.length?'対象 '+filteredHistory.length+'件':'この状況の申請はありません。';appendHistory();","appendHistory();")
rep("historyArea.append(historyChips.group,historyCount,historyList,more);more.onclick=appendHistory;filterHistory(historyFilter135);","historyArea.append(historyChips.group,historyCount,historyList,more);more.onclick=()=>{if(current()){historyLimit281+=50;appendHistory();}};filterHistory(historyFilter135);")
rep("const refresh=document.createElement('button');refresh.type='button';refresh.textContent='申請履歴を更新';refresh.onclick=()=>{if(current())load();};","const refresh=document.createElement('button');refresh.type='button';refresh.className='soft';refresh.style.minHeight='44px';refresh.textContent='申請履歴を更新';refresh.onclick=()=>{if(current())load();};historyTitle.after(refresh);")
rep("targetLabel,button,msg,historyArea,refresh);","targetLabel,button,msg,historyArea);")
rep("if(error?.isAccessError||['42501','PGRST301','PGRST303'].includes(error?.code))clearSelection208();","if(error?.isAccessError||['42501','PGRST301','PGRST303'].includes(error?.code)){clearSelection208();historyFilter135='all';historyLimit281=10;}")
rep('更新280','更新281')
p.write_text(x)
