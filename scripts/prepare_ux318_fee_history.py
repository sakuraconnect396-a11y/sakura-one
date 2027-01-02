"""Review-only compact history for long, already settled parent statements."""
import hashlib,sys
from pathlib import Path
root=Path(sys.argv[1])
index=root/'index.html'
module=root/'parent-fees-268.mjs'
new_module=root/'parent-fees-ux318.mjs'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if sha(index)!='0f600fb2f9a7f6dc30af796dc9c553bbd11973f515eb76ebab96704196575ca4' or sha(module)!='ebe3708bbe31ccd83efc8624df759fcb5ab0428cc8f426c43ce7e292ef3c927e':
 raise ValueError('Unexpected base; inspect current source before integration')
x=index.read_text();m=module.read_text()
def replace(s,a,b):
 if s.count(a)!=1:raise ValueError(('Unexpected anchor',s.count(a),a[:80]))
 return s.replace(a,b)
m=replace(m,"   month:row.billing_month, monthLabel:labelMonth(row.billing_month),","   month:row.billing_month, monthLabel:labelMonth(row.billing_month),\n   compactSettledUx318:validYen(amount)&&['paid','waived'].includes(row.payment_status),")
m=replace(m," function card(panel,fee,compact=false){"," function card(panel,fee,compact=false){\n  const settledHistoryUx318=compact==='settled-history';")
m=replace(m,"   disclosure.dataset.feeGroup='waiting:'+fee.month;","   disclosure.dataset.feeGroup=(settledHistoryUx318?'history:':'waiting:')+fee.month;\n   if(settledHistoryUx318)article.dataset.feeHistoryUx318='';")
m=replace(m,"  if(compact){\n   due=el(top,'span',null,'fee-due268');","  if(compact&&!settledHistoryUx318){\n   due=el(top,'span',null,'fee-due268');")
m=replace(m,"  if(!compact){el(dl,'dt','支払い期限');due=el(dl,'dd');}","  if(!compact||settledHistoryUx318){el(dl,'dt','支払い期限');due=el(dl,'dd');}")
m=replace(m,"  if(compact){\n   let caution='支払い済みなら再払い不要。';","  if(compact&&!settledHistoryUx318){\n   let caution='支払い済みなら再払い不要。';")
m=replace(m,"  for(const fee of entries)card(detail,fee);","""  // Short histories still open all details in one tap. Long histories show
  // settled months' status and amount first; unknown fee/status stays full.
  const compactHistoryUx318=key==='history'&&entries.filter(f=>f.compactSettledUx318).length>=4;
  for(const fee of entries)card(detail,fee,compactHistoryUx318&&fee.compactSettledUx318?'settled-history':false);""")
x=replace(x,"import('./parent-fees-268.mjs')","import('./parent-fees-ux318.mjs')")
# The same CSS used by already-confirmed waiting month summaries supplies
# a visible disclosure arrow and keyboard/touch target. No new CSS scale.
new_module.write_text(m);index.write_text(x)
print('index',sha(index));print('module',sha(new_module))
