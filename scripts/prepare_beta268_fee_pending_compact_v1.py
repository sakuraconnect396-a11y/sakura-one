"""Exact beta267: compact other-month fee confirmation cards, no financial logic change."""
import hashlib,sys
from pathlib import Path
d=Path(sys.argv[1]);p=d/'index.html';source=d/'parent-fees-225.mjs'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='12cea169a4d83bdf8d85da35b1e233c9067d937e9e6212b1fee1b82de5ac1f4d'
assert hashlib.sha256(source.read_bytes()).hexdigest()=='3646affbc9dbd38ca624bbb0d5feced6c9d627e84b57f79adecc3088fda3ed3a'
x=p.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a[:100],x.count(a));x=x.replace(a,b)
rep("import('./parent-fees-225.mjs')","import('./parent-fees-268.mjs')")
rep('</style><style id="upcomingAttendance174">','''</style><style id="feeWaitingCompact268">
#cloud20 .parent-fees-v1 .fee-waiting-card268{padding:0;min-width:0}
#cloud20 #account20 .fee-waiting-card268 details.fee-waiting268{margin:0;padding:0;border:0;background:transparent;min-width:0;border-radius:inherit}
#cloud20 #account20 .fee-waiting268>summary{padding:10px 12px;min-height:44px;box-sizing:border-box;cursor:pointer;line-height:1.4;overflow-wrap:anywhere;display:block;list-style:none}
#cloud20 #account20 .fee-waiting268>summary::-webkit-details-marker{display:none}
#cloud20 #account20 .fee-waiting268>summary:not([data-kind]):not([data-break]){border-radius:11px}
#cloud20 .fee-waiting268>summary .fee-card-head-v1{display:flex;width:100%;gap:5px}
#cloud20 .fee-waiting268 .fee-month-title268{font-weight:750;font-size:1rem}
#cloud20 .fee-waiting268 .fee-month-title268::before{content:'▸ ';color:#84244b}
#cloud20 .fee-waiting268[open] .fee-month-title268::before{content:'▾ '}
#cloud20 .fee-waiting268 .fee-state-v1{font-size:.82rem;max-width:100%;box-sizing:border-box}
#cloud20 .fee-waiting268 .fee-amount-v1{font-size:1.25rem;color:#81224c}
#cloud20 .fee-waiting268 .fee-due268{display:block;margin-top:4px;font-size:.88rem;font-weight:500}
#cloud20 .fee-waiting268 .fee-waiting-caution268{display:block;margin-top:5px;font-size:.8rem;font-weight:500;color:#5d3b49}
#cloud20 .fee-waiting268[open] .fee-waiting-caution268{display:none}
#cloud20 .fee-waiting268 .fee-waiting-body268{border-top:1px solid #e9cbd8;padding:8px 12px 12px}
#cloud20 .fee-waiting268 .fee-waiting-body268 p{margin:8px 0 0}
</style><style id="upcomingAttendance174">''')
rep('更新267','更新268')
p.write_text(x)
x=source.read_text()
rep(""" function card(panel,fee){
  const article=el(panel,'article',null,'fee-card-v1');
  article.dataset.feeMonth=fee.month;
  const head=el(article,'div',null,'fee-card-head-v1');
  el(head,'h4',fee.monthLabel);
  el(head,'span',fee.status,'fee-state-v1').dataset.tone=fee.tone;
  const amountLine=el(article,'strong',null,'fee-amount-v1');""",""" function card(panel,fee,compact=false){
  const article=el(panel,'article',null,'fee-card-v1');
  article.dataset.feeMonth=fee.month;
  let top=article,body=article;
  if(compact){
   article.classList.add('fee-waiting-card268');
   const disclosure=el(article,'details',null,'fee-waiting268');
   disclosure.dataset.feeGroup='waiting:'+fee.month;
   disclosure.open=expandedGroups.includes(disclosure.dataset.feeGroup);
   top=el(disclosure,'summary');
   body=el(disclosure,'div',null,'fee-waiting-body268');
  }
  const head=el(top,compact?'span':'div',null,'fee-card-head-v1');
  el(head,compact?'span':'h4',fee.monthLabel,compact?'fee-month-title268':'');
  el(head,'span',fee.status,'fee-state-v1').dataset.tone=fee.tone;
  const amountLine=el(top,'strong',null,'fee-amount-v1');""")
rep("""  const dl=el(article,'dl');""","""  let due;
  if(compact){
   due=el(top,'span',null,'fee-due268');due.append('支払い期限：');
  }
  const dl=el(body,'dl');""")
rep("""  el(dl,'dt','支払い期限');
  const due=el(dl,'dd');
  if(fee.deadlineDate)el(due,'time',fee.deadline).dateTime=fee.deadlineDate;
  else due.textContent=fee.deadline;""","""  if(!compact){el(dl,'dt','支払い期限');due=el(dl,'dd');}
  if(fee.deadlineDate)el(due,'time',fee.deadline).dateTime=fee.deadlineDate;
  else due.append(fee.deadline);""")
rep("""  if(fee.tone==='waiting'){
   const alreadyPaid=el(article,'p',null,'fee-guide-v1');""","""  if(compact){
   let caution='支払い済みなら再払い不要。';
   if(fee.guidance!=='pay')caution+=' 支払う前にコーチへ確認。';
   else if(fee.isFutureMonth)caution+=' 今月分とは別の請求です。';
   el(top,'small',caution+' 明細を確認','fee-waiting-caution268');
  }
  if(fee.tone==='waiting'){
   const alreadyPaid=el(body,'p',null,'fee-guide-v1');""")
rep("   const notPaid=el(article,'p',null,'fee-guide-v1');","   const notPaid=el(body,'p',null,'fee-guide-v1');")
rep("""  el(root,'h3','ほかの月で支払い確認が済んでいない分');
  for(const fee of waiting)card(root,fee);""","""  el(root,'h3','ほかの月で支払い確認が済んでいない分（'+waiting.length+'件）');
  for(const fee of waiting)card(root,fee,true);""")
(d/'parent-fees-268.mjs').write_text(x)
