"""Prioritize unresolved member makeup history only; exact UX319 overlay."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
if hashlib.sha256(p.read_bytes()).hexdigest()!='140a2f997e2b4d73c6efba38ad44ab1327ac93546180891f9cbdb21d4a871081':
 raise ValueError('Unexpected base; review current source before integration')
x=p.read_text()
def replace(a,b):
 global x
 if x.count(a)!=1:raise ValueError(('Unexpected anchor count',x.count(a),a[:80]))
 x=x.replace(a,b)
replace(""" let shown=0,filteredHistory=history;
 const historyChips=attendanceChips135('振替の状況で絞り込む'),historyList=scheduleElement037('div'),historyCount=scheduleElement037('p');historyCount.setAttribute('role','status');""",""" let shown=0,filteredHistory=history;
 // Keep the server order within each group, without mutating the original
 // history used for exact receipts and eligible source/target checks.
 const pendingUx320=history.filter(h=>h.status==='pending');
 const unknownUx320=history.filter(h=>!['pending','approved','rejected'].includes(h.status));
 const settledUx320=history.filter(h=>['approved','rejected'].includes(h.status));
 const historyOrderUx320=scheduleElement037('small','確認待ち'+(unknownUx320.length?'・状況不明':'')+'を先に表示しています。各グループは新しい申請順です。');
 if(!pendingUx320.length)historyOrderUx320.textContent='状況不明を先に表示しています。各グループは新しい申請順です。';
 historyOrderUx320.dataset.makeupOrderUx320='';
 const historyChips=attendanceChips135('振替の状況で絞り込む'),historyList=scheduleElement037('div'),historyCount=scheduleElement037('p');historyCount.setAttribute('role','status');""")
replace(""" function filterHistory(value){if(value!==historyFilter135)historyLimit281=10;historyFilter135=value;filteredHistory=value==='all'?history:history.filter(h=>h.status===value);shown=0;historyList.replaceChildren();""",""" function filterHistory(value){if(value!==historyFilter135)historyLimit281=10;historyFilter135=value;
  filteredHistory=value==='all'?[...pendingUx320,...unknownUx320,...settledUx320]:history.filter(h=>h.status===value);
  historyOrderUx320.hidden=value!=='all'||!(pendingUx320.length+unknownUx320.length)||(!settledUx320.length&&!(pendingUx320.length&&unknownUx320.length));
  shown=0;historyList.replaceChildren();""")
replace(' historyArea.append(historyChips.group,historyCount,historyList,more);',' historyArea.append(historyChips.group,historyCount,historyOrderUx320,historyList,more);')
p.write_text(x)
print(hashlib.sha256(p.read_bytes()).hexdigest())
