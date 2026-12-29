"""Exact beta302: don't coerce unknown receipt amounts or aggregate unknown statuses."""
import hashlib,sys
from pathlib import Path
d=Path(sys.argv[1]);p=d/'index.html';src=d/'coach-fee-receipts-284.mjs'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='61cd5eea14d77b6520448bad9215879dffc60694a38d46c636d329cff2c23c8b'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='f36e3694cd36c5f65623546e66a20d77525f74121cd20ecbcb3d514709407a2e'
x=src.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a,x.count(a))
 x=x.replace(a,b)
rep("const yen=value=>new Intl.NumberFormat('ja-JP').format(value)+'円';","const yen=value=>new Intl.NumberFormat('ja-JP').format(value)+'円';\nconst validYen303=value=>Number.isSafeInteger(value)&&value>=0;\nconst amountText303=value=>validYen303(value)?yen(value):'金額を確認できません';")
rep("  const totals=el('ul');\n  for(const [key,label]", "  const totals=el('ul'),complete303=results.every(b=>validYen303(b.amount)&&own(labels,b.payment_status));\n  if(complete303)for(const [key,label]")
rep("  rows.append(el('h5','絞り込み結果の合計'),totals);","  if(complete303)rows.append(el('h5','絞り込み結果の合計'),totals);\n  else{const notice=el('p','金額や支払い状況を確認できない明細があります。合計は表示していません。');notice.setAttribute('role','status');rows.append(notice);}")
rep("b.course_name+' ／ '+yen(b.amount)+' ／ '+method+' ／ '+state","b.course_name+' ／ '+amountText303(b.amount)+' ／ '+method+' ／ '+state")
(d/'coach-fee-receipts-303.mjs').write_text(x)
h=p.read_text();assert h.count('./coach-fee-receipts-284.mjs')==1 and h.count('更新302')==1
p.write_text(h.replace('./coach-fee-receipts-284.mjs','./coach-fee-receipts-303.mjs').replace('更新302','更新303'))
